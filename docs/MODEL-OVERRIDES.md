# Native model-override format contract

**Contract: `queuetie.model-override.v1`; owner: task 13.01.** The requirements in
this document are normative. Task **13.02 implements native catalogue structural
validation and safe serialization** in this development snapshot. Task **13.03**
implements [structural model authoring](MODEL-AUTHORING.md), including bounded
file/stdin capture and existing batch/preview/editor paths. Task **13.04** qualifies
[lifecycle, definition snapshots and recovery](MODEL-LIFECYCLE.md). Task **13.05**
implements [raw inspection, filters, comparisons and views](MODEL-INSPECTION.md).
Task **13.06** implements [exact joint-unit summaries](MODEL-UNITS.md).
Provider resolution, explicit CLI authoring policies and strict model/unit checks
are implemented; see the [current user guide](NATIVE-MODELS.md) and
[executor contract](MODEL-EXECUTOR-CONTRACT.md). The package version
remains 0.20.1 pending release qualification; the unmodified 0.20.1 release does
not accept this field. JSON examples below require safe comment encoding when
embedded in Markdown, not literal pasting of delimiter-containing raw strings.

This document fixes the data contract, not a provider's specification grammar.
See the [executor contract](MODEL-EXECUTOR-CONTRACT.md) for meaning and the
[implementation plan](MODEL-OVERRIDES-PLAN.md) for task ownership. MUST, MUST NOT
and SHOULD describe required behavior and recommendations. The status paragraph
above distinguishes structural storage from explicit provider interpretation.

## 1. Authority and storage schema

`TASKS.md` remains authoritative for a live task's definition. Each actual task,
including an organizational parent task or gate, MAY carry one optional
`model_override` field inside its existing `<!-- task: ... -->` JSON object.
A group/sequence container is not a task and does not acquire the field.

Illustrative complete metadata (the provider and grammar here are fictional):

```json
{
  "requires": [],
  "after": [],
  "priority": 100,
  "unit": null,
  "model_override": {
    "provider": "example",
    "spec": "reasoner-large;effort=high"
  }
}
```

The existing scheduling fields and optional labels/aliases/parent retain their
own validation rules. This addition does not make unrelated unknown keys valid.

| Element | Required shape and meaning |
| --- | --- |
| `model_override` absent | Valid; there is no explicit request and choice is delegated to the executor. |
| `model_override` present | A JSON object with exactly the two keys `provider` and `spec`. |
| `provider` | A string fully matching `[a-z][a-z0-9_-]{0,63}`. |
| `spec` | A nonblank Unicode scalar string satisfying the rules below. |
| Stored `model_override: null` | Invalid, not another spelling of absence. |
| Empty object, partial pair, or additional nested key | Invalid. |
| Non-object override or non-string member | Invalid; no coercion. |

JSON key order is not semantic. Duplicate keys are errors even if their values
are equal, including escaped spellings that decode to the same key. Reject them
in the existing metadata decoder, before a last-key-wins dictionary loses the
evidence. This includes a duplicate outer `model_override` and duplicate nested
`provider` or `spec`. Invalid JSON, non-finite numbers and malformed text remain
errors at the ordinary JSON boundary.

The version identifier above versions this contract document/profile. It is NOT
a new `schema` member of the pair. A stored `schema`, `model`, `description`,
`parameters` or `credentials` key inside the pair is an unknown-key error.

### Whole-pair operations

Setting or replacing an override MUST supply and replace both members as one
logical field. It MUST NOT combine a new provider with an old specification.
Clearing removes the entire `model_override` key; clearing an absent key is a
no-op. Reapplying the identical decoded pair is a no-op for this field. JSON
member order or equivalent escape spelling alone is not a model change.

All targets of an explicit-set edit are validated before publishing its proposed
generation. This is logical pair integrity under the existing writer/recovery
protocol, not a new promise of multi-file database transactions. Unchanged
specifications and unrelated task spans MUST NOT be rewritten gratuitously.

## 2. Provider identifier

Identifiers contain 1 through 64 ASCII characters (and therefore bytes). The
first is a lowercase ASCII letter; subsequent characters are lowercase letters,
digits, `_` or `-`. Matching is over the ENTIRE decoded string: a trailing LF,
space or other suffix is invalid. There is no case folding or whitespace trim.
`Codex`, `1model`, `../codex`, `a.b`, `a/b`, `a\\b`, and the empty string fail.

The identifier is a registry key, not an import expression, path, URL, executable
name, shell command or package-install instruction. Syntax validity MUST NOT
require a matching provider plugin. The identifiers `codex`, `claude`, `grok`,
`kimi` and `deepseek` meet this structural grammar; that says nothing about their
provider-specific grammars or current service access. Other well-formed identifiers
remain allowed. There is no provider-name whitelist in catalogue parsing.

## 3. Exact specification string

The decoded string is the sole stored authority. Preserve its exact sequence of
Unicode scalar values, including leading/trailing whitespace, case, combining
characters, line endings and final newline. No trimming, Unicode normalization,
environment expansion, interpolation, template processing, shell evaluation,
variable substitution, home expansion or plugin-canonical replacement is allowed.
`café` and `cafe\u0301`, for example, can be different raw specifications even when
they look alike. Alternative JSON spellings decoding to identical scalars are
the same string; source-escape spelling is not itself model semantics.

A specification is opaque to the core. JSON-looking text inside it remains a
string, not an object to merge into metadata. A plugin MAY return an advisory
canonical spelling or interpretation later; neither replaces this string.
Credentials and other secrets MUST NOT be stored here. The core cannot identify
every secret hidden in arbitrary opaque text; this is an authoring boundary,
not a claim of universal secret detection or redaction.

### Byte limit and nonblank rule

The maximum is **16,384 bytes (16 KiB)** in strict UTF-8 encoding of the complete
DECODED string. Count all whitespace and line terminators. The limit is inclusive
and is fixed for contract v1, not a project-tunable parsing rule. It is not a
character/grapheme count, the length of JSON escape spelling, the metadata block
size, or the size of the provider identifier plus specification.

Examples: 16,384 ASCII `x` characters fit; another `x` fails. 4,096 U+1F9E0
characters fit exactly (four UTF-8 bytes each); one additional ASCII character
fails. A string of 16,384 `<` characters fits even though safe JSON escaping
makes its serialized representation much larger. Future transport/output limits
must allow this required encoding overhead rather than rejecting a valid spec.

An empty string is invalid. A string containing only codepoints in the following
**frozen blank set** is also invalid:

```text
U+0009..U+000D   U+001C..U+0020   U+0085   U+00A0   U+1680
U+2000..U+200A   U+2028..U+2029   U+202F   U+205F   U+3000
```

Use this explicit set rather than an interpreter-version-dependent Unicode
classification table. This predicate tests blankness without stripping or
normalizing the value. U+200B and U+FEFF are not blank by this definition. The
structural check does not require a visibly rendered glyph; a provider can apply
stricter grammar. The frozen ranges and byte limit also appear in the executable
[contract profile](../tests/fixtures/model_overrides/contract.json).

### Unicode and every scalar control

Reject U+0000 (NUL) anywhere, and reject any unpaired surrogate U+D800..U+DFFF.
A valid JSON UTF-16 surrogate-pair escape that decodes to one non-BMP scalar is
allowed and counted by its decoded UTF-8 width. Invalid UTF-8 input MUST fail;
never replace it with U+FFFD, drop bytes or use a surrogate-escape error handler.

**All other Unicode scalar values are allowed structurally**, subject to the
nonblank and byte rules. In particular, remaining C0 controls U+0001..U+001F,
DEL U+007F, and C1 controls U+0080..U+009F MUST be safely escaped when serialized,
not removed or changed. TAB/LF/CR are permitted, including mixed line endings.
Line separators, bidirectional/format characters and noncharacters are also
preserved and safely escaped. Accepting a scalar does not assert that a provider
accepts it as model syntax. A string composed only of controls in the blank set
still fails the blankness check.

### Multiline, file and stdin rules

String, file and stdin inputs share the same decoded-string rules. File/stdin
input is captured once as bytes, decoded as strict UTF-8 WITHOUT universal-newline
translation, and checked before publication. LF, CRLF and lone CR remain distinct;
retain the final newline and all significant whitespace. UTF-8 BOM bytes in a
specification input decode to U+FEFF data; do not strip them. This does not change
the catalogue/config file's own existing BOM policy.

Task 13.03 implements these input contracts. Capture is bounded;
invalid/oversized input must not allocate an ID, partially change a pair or
publish a task edit. The specification limit counts decoded UTF-8 data, not a
text-mode operating system transformation.

## 4. Safe Markdown metadata serialization

When a metadata comment is rewritten, its JSON MUST be a single physical line
of ASCII: escape non-ASCII scalars and controls with JSON escapes; escape `"` and
backslash as required; additionally escape literal `<` and `>` as `\u003c` and
`\u003e` inside JSON strings. Short control escapes (`\n`, `\r`, `\t`, etc.)
and equivalent `\uXXXX` escapes are both valid. Non-BMP scalars may use valid
surrogate-pair escapes. This is encoding, not string normalization.

The literal outer delimiters remain `<!-- task: ` and ` -->`. For example:

```html
<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null, "model_override": {"provider": "example", "spec": "x\n\u003c!-- task: {} --\u003e\r\n"}} -->
```

The decoded specification above is `x`, LF, `<!-- task: {} -->`, then CRLF. It
cannot close the metadata comment, add another task comment, create a heading,
anchor, checkbox or fence, or be split into structural source lines.
The writer MUST retain surrounding catalogue line endings, unrelated bytes and
file modes. It does not reformat whole catalogues just to canonicalize strings.

A reader may accept equivalent valid Unicode/JSON escape spellings in a safely
bounded hand-edited metadata block. It MUST reject malformed or ambiguous comment
boundaries rather than truncate the specification or reinterpret its tail as
prose. Task 13.02 implements this boundary in `catalogue.read_tasks`, the shared
`catalogue.validate_metadata` / `catalogue.serialize_metadata` path, and the
provider-independent `model_overrides.validate_model_override` helper. Existing
add/edit metadata rewrites use that serializer. A literal nested comment opener
or early terminator is an invalid storage boundary; escape angle brackets first.
The independent test-only serializer remains an oracle, not production code.

## 5. Raw inspection schema

Definition-bearing inspection (13.05) emits one detached field:

```json
{"model_override": null}
```

or:

```json
{"model_override": {"provider": "example", "spec": "reasoner-large;effort=high"}}
```

The wrapper objects here are fragments of the ordinary result's `data` payload,
not replacement CLI envelopes. Inspection null means absence in storage; it is
NOT a valid stored object to copy back verbatim. A present object always preserves
the raw decoded pair. Consumers cannot mutate the tracker's definition through a
returned dictionary. Model changes are metadata changes, not prose changes.

Ordinary inspection MUST NOT load a plugin, and lack of one cannot erase the raw
pair. A derived description or validation status is a separate, explicit
resolution result, never another stored field. Safe human display uses a quoted,
escaped representation of the spec, not literal terminal control sequences.
JSON output MUST remain valid JSON; any display escaping must decode to the same
raw value. Details of resolution are in the executor contract and groups 14–16.

## 6. Compatibility and non-goals

Support for readers/writers from queuetie 0.20.1 is explicitly dropped. There is
no extension comment, sidecar assignment file, compatibility mode, downgrade
writer or automatic information-losing fallback. A future catalogue containing
this native field requires a supporting release. Catalogues and old archived
definitions lacking the field remain naturally valid: they simply delegate.
Do not migrate those definitions to stored null or infer an override.

No default model, inheritance, phase overrides, credentials, model ranking,
execution, network checks or persisted derived description is introduced by
this contract. No new state/config schema number is required merely to describe
this optional task field; later owners must change those schemas only when their
actual formats change. The CLI envelope remains independently versioned.

## 7. Fixtures, acceptance and downstream hand-off

The [fixture README](../tests/fixtures/model_overrides/README.md) documents
[contract.json](../tests/fixtures/model_overrides/contract.json) and
[cases.json](../tests/fixtures/model_overrides/cases.json). The latter preserves
raw metadata JSON for absent/complete/partial/null/extra-key/wrong-type cases,
duplicate keys and malformed input. Golden accepted values include exact raw
inspection pairs and decoded UTF-8 sizes; rejected values have test-local reason
and field classifications, not newly promised public CLI error codes.

Run the test-only specification checks:

```bash
python3 scripts/test.py --pattern test_model_override_contract.py
```

The [test-only reference](../tests/model_override_contract.py) is intentionally
independent of runtime parsing and provider discovery. It exercises this profile,
not a claim of working model-specific CLI support. Task 13.02 reuses all 88 raw
cases against the real parser/serializer and adds source-span, repeated-cycle,
fence, CRLF, mode and no-publication tests. For JSON fixtures, lexical angle
escaping supplies the outer comment boundary without decoding/re-encoding away
duplicate keys or invalid JSON. Unsafe literal boundary cases are tested separately.

Run production storage qualification with:

```bash
python3 scripts/test.py --pattern 'test_model_override_storage*.py'
```

The source CLI, fresh Bash wrapper and actual sdist-built wheel all exercise the
same native-storage scenario. Task 13.03 adds a separate production authoring
scenario and focused tests; see [authoring](MODEL-AUTHORING.md).
Task 13.04 adds provider-free lifecycle/snapshot tests and archive-recovery
hardening; see [lifecycle qualification](MODEL-LIFECYCLE.md).
Task 13.05 adds [raw inspection](MODEL-INSPECTION.md), exact model deltas and
provider-free generated views. 13.06–13.08 own units/publication and full feature
qualification. Those tasks and all provider tasks remain separate.
