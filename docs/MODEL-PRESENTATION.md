# Model presentation and safe completion

Task **16.05** completes discoverability for the existing native model commands.
A request is an exact provider/specification pair, **not execution evidence**.
No model ranking, model API call, model-name catalogue, default inheritance or
automatic approval is introduced.

## Find requests without reading Markdown

```bash
queuetie status --has-model --label core --sort id --limit 10
queuetie status --no-model --state pending
queuetie status --model-provider example --model-provider other --sort id
queuetie status --model-provider example --state removed --json
queuetie status 01.01
queuetie status --tree
```

`--has-model` means the definition explicitly stores a pair. `--no-model` means
absence: the executor chooses. `--model-provider` compares exact stored provider
identifiers; repeat it for OR. Other filter categories combine with AND. Labels,
lifecycle states, groups, literal title/description search, priorities, sorting
and paging retain their existing semantics. Filter before sorting, then paginate;
`matched`, `displayed` and `next_offset` describe that snapshot. Completed,
optional and archived definitions participate in inventory. Unknown but valid
provider identifiers are useful filters, not errors or availability claims.

Presence flags are mutually exclusive; a provider filter with `--no-model` is an
argument error. Inventory cannot combine with an addressed task, sequence, tree,
context, history, impact or dependencies. This preserves complete organizational
ancestry in `--tree` rather than silently dropping parents through filtering.
Trees retain compact request indicators. Filtering does not change scheduling,
unit membership or the next recommendation; only `plan --exclude-model`, an explicit
caller view described in [USAGE](USAGE.md), leaves requests out of a recommendation. Ordinary inventory does not perform
provider discovery or interpretation; completion is a separate advisory lookup.

## Raw and resolved views

Compact inventory, tree, sequence and next-work displays show `[model: ...]` only
for explicit requests. Specifications use ASCII JSON-string escaping. Previews
have an 80-character encoded-spec budget, stop at an entire scalar/escape, and
explicitly say `(truncated)`. Addressed status/context and other full request
views display the entire escaped specification, including significant spaces,
CRLF, tabs, Unicode, control characters and literal shell/Markdown syntax.
Copy the JSON value, not its truncated human preview, to recover exact text.

```bash
queuetie status 01.01 --json
queuetie status 01.01 --resolve-model
queuetie status --has-model --limit 10 --resolve-model --json
queuetie model describe --provider example --spec-file specification.txt
queuetie check --models
queuetie check --strict-models --model-scope all
```

Raw reports retain exact `model_override` data. `--resolve-model` additionally
interprets the displayed requests using explicitly authorized local providers;
only returned-page requests are resolved in paged inventory. The interpretation
is separate `model_resolution` data, not replacement task metadata. Standalone
`model describe` uses no implicit project; only `--root` supplies project context.
Neither inspection nor a provider suggestion implies account/model access.

| Resolution status | Meaning |
| --- | --- |
| `not_applicable` | No override; the executor chooses. |
| `unchecked` | No interpretation was requested, or authoring validation was explicitly skipped. Raw-only reports need not add a resolution object. |
| `unvalidated` | No usable selected provider, for example missing, disabled or untrusted. Not a successful validation. |
| `valid` | A local provider accepted this exact request and returned a validated result structure. Not proof of execution or live service support. |
| `invalid` | The selected provider rejected the specification. |
| `plugin_error` | Configuration, selection, import/interface, runtime or result validation failed; inspect the typed reason and diagnostics. |

Inspection can succeed while displaying an unsuccessful resolution. Standalone
`--strict` requires `valid`; `check --models` rejects invalid/plugin failures and
warns for unvalidated requests; `--strict-models` also rejects those warnings.
No-override delegation is permitted by catalogue checks. Unit statuses are a
separate structural vocabulary: `delegate`, `uniform`, `mixed`, and `conflict`.
`--single-model-units` checks agreement, not model quality or scheduling validity.
See [resolved inspection](MODEL-RESOLVED-INSPECTION.md),
[standalone description](MODEL-DESCRIBE.md), [checks](MODEL-CHECKS.md) and
[unit requests](MODEL-UNITS.md) for complete contracts.

## Metadata-only provider completion

Use the packaged [Bash asset in place](SHELL-COMPLETION.md). It completes:

- Canonical commands/actions, actual parser flags and fixed policy/scope choices.
- Provider names for `add/edit/status --model-provider`, `model describe
  --provider`, `providers list --provider`, and provider-administration operands.
- Exact `--candidate` IDs for the explicitly named provider, plus file paths for
  `--spec-file` and `--model-spec-file` (including spaces and equals forms).

Flags, action names, choices, help and version do **not even discover providers**.
Only provider-valued completion captures native configuration and lists file or
installed entry-point metadata. It never imports plugin modules or calls entry
points, reads provider source for review, captures artifacts, reads trust stores,
starts workers, makes API requests, creates a venv, initializes/repairs a tracker,
approves anything or stores a persistent completion cache.

Names are sorted and deduplicated, not ranked. Disabled, untrusted and conflicting
registrations remain descriptive suggestions. Candidate IDs identify metadata,
not approval or a fresh code fingerprint. Status-filter suggestions additionally
include providers stored in live/archived definitions, including uninstalled
ones, and omit already supplied provider values. A typed valid identifier remains
usable without being suggested. Invalid names and metadata diagnostics are never
emitted as shell candidates. Invalid/racing relevant configuration fails quietly
without a guessed fallback; static flags/actions remain available.

The helper honors native user configuration, discovery switches, explicit roots
and repeated `--provider-directory` options before and after nested actions.
For `model describe`, an ambient project is not read without `--root`; `providers
--no-project` also excludes it. Inventory-filter completion may read a coherent
tracker snapshot, but does not generate task details or resolve models.

Completion runs Python in isolated/no-bytecode mode. It enumerates installed
registrations of the interpreter selected by `QUEUETIE_COMPLETION_PYTHON` (default
`python3`), which may differ from a wrapper's venv. Select the same existing
interpreter used by the intended command to see that installation's metadata.
Project Python modules and ambient `PYTHONPATH` cannot shadow helper imports.

Interactive Readline splits unquoted `=` and `:` tokens and retains quote syntax.
The helper reconstructs literal arguments up to its UTF-8 byte cursor, preserving
quoted/escaped spaces, empty arguments and significant quoted whitespace. It
returns only the portion Readline replaces, so `--provider=` and `file:` are not
inserted twice. Global `COMP_WORDBREAKS` is unchanged. This transport does not use
`eval` or perform variable, command or glob expansion; unsupported shell-operator
contexts fail quietly rather than inventing an interpretation. Programmatic Bash
function callers without a Readline buffer retain the existing COMP_WORDS path.

## Diagnostics and secret boundaries

Human model text, resolved descriptions and diagnostics escape terminal controls,
C1, bidi/format characters and Unicode separators. Dynamic general/argument error
text also escapes physical line controls so unrecognized arguments cannot forge
terminal lines. JSON output uses reversible ASCII escaping while preserving all
decoded strings, field names, status/reason values and exit behavior. No source
metadata is normalized, redacted, clipped or rewritten by this presentation.

The existing worker boundary withholds ambient credential environment, raw
stdout/stderr chatter and unexpected exception text. Known credential-bearing
native settings are rejected without echoing their keys or values. Specifications,
explicit settings and provider diagnostic messages must contain **no secrets**:
opaque text cannot be reliably classified or universally redacted. This is not a
sandbox or a guarantee against an approved malicious plugin reading host files.
Help/completion do not load that plugin at all. See the
[configuration guard](PROVIDER-CONFIGURATION.md) and [worker boundary](PROVIDER-WORKERS.md).

## Verification

`test_model_presentation_completion.py` covers real file/entry-point metadata,
armed malicious-plugin sentinels, disallowed execution/trust/artifact calls,
standalone/project scoping, repeated directories, prefixes, invalid configuration,
Bash paths, raw Unicode, filters/labels/pages/tree, help and diagnostic escaping.
`test_model_readline_completion.py` additionally sends real Tab keystrokes through
an interactive Bash pseudo-terminal, checking actual insertion (including equals,
candidate colons, quoted roots and filenames), byte cursors and nonexpanding
literal reconstruction; it is not only a synthetic COMP_WORDS test.
The shared `model_presentation_scenario.py` runs through source, a fresh/reused
wrapper and an sdist-built installed wheel, including approved local resolution,
ambient-credential/chatter checks and byte/mode/mtime-preserving reads.
Historical cases remain; three obsolete no-provider-suggestion assertions were
updated to keep their static-help/flag and no-extra-operand guarantees, with the
new metadata-only discovery contract tested separately. No test case was removed.
Other platform and group gates retain their independent scope.
