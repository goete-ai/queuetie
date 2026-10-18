# Raw model-request inspection

**Implemented by task 13.05.** This is structural, provider-free inspection of the
[stored request](MODEL-OVERRIDES.md), not provider validation, a model ranking, or
proof of execution. [Authoring](MODEL-AUTHORING.md) and
[lifecycle preservation](MODEL-LIFECYCLE.md) remain independent of plugins.

Task **16.02** adds [explicit resolved inspection](MODEL-RESOLVED-INSPECTION.md).
All guarantees below describe the unchanged raw/default view; only an explicit
`--resolve-model` additionally invokes trusted providers.

## Detached task reports

Every individual task-definition report exposes `model_override` as either the
exact decoded `{ "provider": "example", "spec": "model;effort=high" }` pair or
JSON null. Null means that the task has no stored override and delegates choice
to its executor. It is not a valid object to copy back into stored metadata.
The original `metadata` object remains available on ordinary status/inventory
rows and still omits the optional field when it is absent.

```bash
queuetie status 01.01 --json
queuetie status 01.01 --context --json
queuetie status --all --json
queuetie status --tree --json
queuetie status --sequence delivery --json
queuetie next --json
```

The field is present in live/removed status, inventory rows, context and its
member definitions, sequence member reports and the context's closing-gate
record, tree rows, strict `next` selection, dependency subject/dependant rows,
reopen-impact subject/affected rows, and task history's definition summary.
The completed/empty `next` result has both `task: null` and `model_override: null`.
Aliases resolve to the canonical task before reading its request.

History's removal events expose the pair from their **archived definition**;
it can differ from the current definition after restoration and editing. Done
and progress-note events do not acquire fabricated execution-model fields. The
pair in a definition or historical archive means requested, not executed.

All returned pairs are detached dictionaries, including copies nested in metadata,
context members and comparison/preview deltas. Mutating them cannot mutate the
tracker's captured definitions, archives, other returned copies, or later reports.
Reads use the captured project snapshot, not subsequent filesystem edits.

ID/reference lists, dependency edges and historical selection records are not
expanded into full definitions. Sequence/group containers have no own override.
Task **13.06** adds [complete live-unit summaries](MODEL-UNITS.md) to addressed
status/context, plan/ready and selection results, without inherited values or
provider resolution. Inventory stays a per-item projection; addressed status adds
`unit_model`. Ordinary plans and ID-only output retain their scheduling semantics.

## Inventory filters

```bash
queuetie status --has-model --json
queuetie status --no-model --json
queuetie status --model-provider example --json
queuetie status --model-provider example --model-provider other --sort id --limit 5
queuetie status --state removed --model-provider example --json
queuetie status --has-model --label core --group 01 --sort priority
```

These options request inventory mode even without `--all`. `--has-model` selects
explicit overrides; `--no-model` selects absent overrides. They are mutually
exclusive. `--model-provider` matches an exact stored provider ID, using the
same lowercase identifier grammar as metadata. Repeat it for OR within provider
values; combine it with lifecycle/group/label/search/priority filters using AND.
Duplicate provider values are deduplicated and sorted in the returned filters.
A provider filter combined with `--no-model` is an argument error.

No provider registry is consulted. A valid unknown or uninstalled provider simply
matches whatever raw definitions use that identifier, possibly zero tasks.
Uppercase, wildcard, path-like or otherwise invalid identifiers fail with
`invalid_arguments` and exit 2. These are identifier filters, not provider
availability or validation filters. Literal search continues to search titles
and descriptions only; it does not start searching raw model metadata.

Pending, completed, removed, optional and gate tasks participate consistently.
Optional inclusion changes eligibility, not inventory membership. Filter first,
sort second, paginate last. Existing stable ties, `matched`, `displayed`, `total`,
`totals` and `next_offset` semantics are unchanged. Empty results are successful.
Only returned-page items build expensive detached detail rows.

The Python entry point is:

```python
tracker.inventory(providers=["example", "other"], has_model=True,
                  states=["pending"], sort="id", limit=5, offset=0)
```

`providers` accepts a list/tuple of valid identifiers. `has_model` accepts exactly
True, False or None; integers are not boolean substitutes. The returned `filters`
object includes `providers` (sorted list) and `has_model` (boolean or null).

Inventory options cannot be combined with a task operand, sequence containers,
context, history, dependencies, impact or tree mode. Shell completion offers the
new flags statically and never loads a provider or offers a task operand after
an inventory selector. Task 16.05 adds separate metadata-only provider-name suggestions;
explicit identifiers remain free values. Ordinary filtering is still provider-free.
See [presentation and completion](MODEL-PRESENTATION.md).

## Comparisons and previews

A change to either raw member of the pair is a metadata change, never a prose
change. Comparison retains the existing `metadata_changes` schema:

```json
{
  "task": "01.01",
  "fields": {
    "model_override": {
      "local": {"provider": "example", "spec": "old"},
      "incoming": {"provider": "other", "spec": "new"}
    }
  }
}
```

Addition/removal uses null on the absent side. Compare exact decoded values:
leading/trailing spaces, Unicode normalization forms and raw LF versus CRLF in
specifications are significant. JSON key order and equivalent escape spellings
are not; ordinary prose comparison retains its existing line-ending policy.
A model-only change leaves `definition_changes` empty. Invalid incoming metadata
is an error, not a successful difference report. The command remains read-only:
exit 0 for equality, 1 for valid differences (`ok: true`), and 2 for invalid input.

Authoring previews expose the same field under `fields.ID.model_override` with
`before` and `after` keys. Set, replace, clear and explicit multi-item changes
are independent of description deltas. Identical pairs and clearing absence are
no-ops. Human previews name the field and print full escaped before/after values.
Human comparison JSON escapes non-ASCII scalars; displayed preview diffs escape
terminal controls, Unicode format characters and nonphysical line separators.
Machine JSON retains the exact raw pair and catalogue diff.
Preview file lists include changes to TODO and configured roadmap projections;
they do not write files or reserve an identity.

## Safe human display and derived views

Compact inventory, tree, sequence and strict-next rows append a model indicator
only for explicit overrides. The provider is followed by a JSON-quoted ASCII
representation of the specification. Long previews stop at a whole scalar/escape
within an 80-character encoded-spec budget and are explicitly marked
`... (truncated)`. This never changes the underlying request. Full item detail,
context, history and model-change previews print the complete escaped string.
ID-only `next --id` and `plan --id` still print just the canonical ID or their
existing sentinel/error result.

Literal control characters, C1 values, bidirectional markers and non-ASCII
scalars are escaped for model display. Human context/removed-definition dumps
also safely reserialize the model metadata if a valid hand-edited JSON comment
contains literal Unicode controls. JSON's `definition` strings and source files
remain exact; ordinary prose/fenced examples are not rewritten by this display
helper. JSON output preserves every decoded raw scalar.

TODO adds compact indicators to existing individual-item labels and a full
**Explicit model requests** section for pending tasks, including optional work.
The section uses reversible JSON-string escapes, so long/multiline requests are
not lost to preview truncation. Completed ancestry may retain a compact indicator
and its canonical link; full completed definitions belong to their reading view
or status. Without any overrides, the old TODO presentation is unchanged.

Configured pending/completed/deferred roadmap projections include the full raw
pair beside each selected definition. An off-view closing gate's acceptance
contract retains that gate's request too. Model text is rendered inside HTML code
elements with Markdown/HTML syntax escaped as entities, so backticks, comments,
links, tags, pipes and backslashes in a specification cannot inject markup.
After HTML entity decoding, the specification portion remains a JSON string that
decodes to exactly the stored value, including maximum-size specifications.

Changing or clearing a request refreshes generated files through the existing
publication path. A hand-edited model-only change makes affected views stale;
`check --generated` detects it and `sync` rebuilds them. Derived views store no
provider resolution, description schema, validation result or execution claim.
TASKS remains authoritative; projections and all inspection can be regenerated
without any provider plugin.

## Verification and boundaries

```bash
python3 scripts/test.py --pattern 'test_model_inspection*.py'
# Full regression checkpoint only; follow the scope policy in TESTING.md.
python3 scripts/test.py
```

The focused suite covers each definition builder, archives, detached mutation
isolation, literal filters, sorting/pages, empty results, source/mtime preservation,
exact comparison/preview deltas, escaping, view freshness and full-size requests.
The shared public-command scenario runs through source, a fresh wrapper and the
wheel built from the delivered source distribution. Active test-only import and
discovery guards enforce the no-provider boundary.

Task 13.06 delivers [unit aggregation](MODEL-UNITS.md); 13.07 owns further publication qualification, and
groups 14–16 own provider resolution and related policies. First-party plugins
remain separate tasks. This work does not close the independent platform or
release gates. Execution evidence in the bundle records the actual interpreter,
platform and results rather than claiming unavailable environments were tested.
