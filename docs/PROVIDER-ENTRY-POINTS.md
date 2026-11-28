# Installed provider registrations

**Implemented owner: 15.03.** The internal discovery layer can now capture
installed `queuetie.providers` entry points from the interpreter actually running
queuetie. It reports registrations, their distributions, installation metadata
receipts and the interpreter environment. It does not import provider modules,
resolve exports, invoke workers, install dependencies, select a candidate or grant
trust. The [CLI](PROVIDER-ADMINISTRATION.md) and [configuration](PROVIDER-CONFIGURATION.md)
adapters are implemented by 15.06–15.07.

## Explicit capture and composition

```python
from queuetie.provider_entry_points import capture_entry_points
from queuetie.provider_discovery import discover_providers

installed = capture_entry_points()
report = discover_providers(entry_points=installed)
assert report.roots[0].source == "bundled"
assert report.roots[0].required
payload = report.as_dict()
```

The mandatory running-package `provider_plugins` directory is always scanned by
`discover_providers`, even if installed capture has errors. Captured file locations
and installed registrations may be passed together. Entries are combined, not
resolved: a bundled, user-file and packaged registration for one provider all
remain visible. All entry-point candidates have `source: "entry_point"` and
`trust: "untrusted"`; project naming, installation, disabled flags or metadata
claims cannot turn them into bundled code or permission to execute.

The existing file-only call remains file-only when `entry_points` is omitted. It
does not implicitly inspect installed metadata. Likewise, importing either module
does not scan anything. Ordinary status, plan, authoring, lifecycle, help and
completion stay provider-free. Native raw overrides still need no validator.
The later registry/configuration service composes these explicit captured inputs.

`disabled_providers` annotates the combined candidate copies without changing IDs,
origins, the original capture, or which registrations are discoverable. No entry
point is loaded just to learn whether it is disabled.

## Interpreter scope and missing installations

`capture_entry_points()` has no alternate-interpreter, search-path, installer or
loader argument. It captures `sys.executable`, `sys.prefix`, `sys.base_prefix`, the
Python implementation/version, and an ordered snapshot of active `sys.path`.
Relative/empty entries are resolved against the current directory once; repeated
resolved aliases are scanned once. It never uses `PATH`, `VIRTUAL_ENV` or a new
reading of `PYTHONPATH` to guess a different installation. Those settings may have
influenced Python startup, but the current interpreter's actual path is authoritative.
It does not dump environment variables or credentials.

```python
presence = installed.inspect_provider("codex")
```

This returns every matching installed candidate, not a winner. Its status is
`present`, `absent`, or `incomplete`. Proven absence has reason
`provider_not_installed_in_active_interpreter`; a failed scan with no match has
`installed_discovery_incomplete` instead. Both include the actual environment.
An absence in this interpreter never asserts absence from another environment;
queuetie does not search other venvs or invoke another Python automatically.
Provider-ID arguments use the existing native grammar.

## Installation metadata, not import discovery

Supported locations are ordinary filesystem `*.dist-info`/directory `*.egg-info`
installations and top-level metadata in a ZIP/egg on the active path. Legacy
`EGG-INFO` in an `.egg` root uses the same rules. Each location is scanned only at
its immediate metadata-container level. No package walk, source scan, `.pth`
execution, import lookup or arbitrary metadata-finder hook is performed. Custom
non-filesystem metadata backends and nested archive subpath importers are outside
this backend's scope; they are not silently consulted as executable extensions.
Editable metadata on the active path is discoverable, but discovering it does not
resolve editable finder mappings or authorize the source tree.

The PyPA entry-point file format is parsed strictly and represented by standard
library `importlib.metadata.EntryPoint` data objects, without calling `load()`.
The high-level name-deduplicating convenience lookup is deliberately not used:
different metadata locations with the same normalized distribution name/version
must remain distinguishable. Avoiding arbitrary distribution finders also keeps
provider discovery from becoming an implicit code-execution path.

Only the exact, case-sensitive `queuetie.providers` section is relevant. Provider
names use `[a-z][a-z0-9_-]{0,63}`. Object references use this SDK's supported ASCII
`module.submodule:object.attribute` shape, at most 512 characters; Python keywords,
expressions, paths, calls, missing exports in the reference syntax, trailing
commands and control characters are rejected. Export existence/interface checks
belong to loading, so missing modules/dependencies and broken provider syntax do
not stop registration discovery. Space/tab around the colon and legacy extras
such as `module:plugin [fast, gpu]` are accepted. The logical metadata value is
retained alongside the canonical object target and sorted extras. Extras are
information, not instructions to fetch or activate dependencies.

Duplicate options/sections, inherited INI defaults and malformed UTF-8/INI are
errors, not last-writer-wins registrations. An invalid individual name or target
is reported and excluded; valid siblings remain visible. A broken metadata
container's identity/structure causes that container's candidates to be excluded.
An unaffected distribution or the mandatory bundled root is not hidden by it.

## Identity and provenance handoff

Each frozen `EntryPointCandidate` contains its provider, location, origin, disabled
state, `EntryPointRegistration` and `DistributionIdentity`. Registration fields
include group, name, logical value, canonical object target and extras. Distribution
fields include original and normalized name, version, metadata location, import
root, layout, declared `Requires-Dist` values, and `Requires-Python`.

Candidate IDs are SHA-256 identities over metadata location, group, name, canonical
object target and extras. Search iteration order and disabled policy do not affect
them. Separate installations stay separate, even with identical names, versions
and target values. A changed target gives a new identity. A changed distribution
version or file content does not redefine the registration location identity.

Receipts bind exact bytes (size and SHA-256, or explicit absence) for
`entry_points.txt`, `METADATA`, `PKG-INFO`, `RECORD`, `SOURCES.txt` and
`direct_url.json`. The combined metadata fingerprint binds those receipts. An
empty metadata file is different from a missing one. Direct-origin metadata is
fingerprinted without printing its possibly sensitive URL; editable classification
is taken only from its explicit boolean `dir_info.editable`. General metadata
bodies and unrelated headers are not copied into reports.

**These are declared installation metadata identities, not verified executable
artifacts.** In particular, `RECORD` declarations are not trusted hashes of the
current installed files: no listed path is opened and no declared dependency is
resolved here. Reports say `identity_scope: "declared_installation_metadata"` and
`source_verified: false`. The receipt/location/requirements handoff allows 15.05
and 14.05 to recheck declarations, capture approved source and dependencies, and
refuse changes before execution. It is not a signed identity, an approval token,
a complete dependency closure or a ready-made `WorkerTarget`. ZIP/legacy/editable
registrations do not imply the current worker already supports their loading mode.

## Failure and resource boundaries

Filesystem enumeration uses pinned, no-follow directory descriptors. Only fixed
metadata filenames are opened, as ordinary files, with a 1 MiB per-file limit;
FIFOs and other special metadata files are refused. ZIP metadata is read
only from fixed named members with the same size bound; duplicates, encryption,
nonregular entries and broken archives are rejected. A location is limited to
100,000 immediate directory entries or ZIP central-directory entries. There is
no recursive traversal or automatic installation/network activity.

### Metadata links inside the interpreter (44.12)

Homebrew's Python keeps each `site-packages` `.dist-info` file as a relative
symlink into its keg. For example,
`/opt/homebrew/lib/python3.14/site-packages/pip-26.1.1.dist-info/METADATA` points
to `/opt/homebrew/Cellar/python@3.14/3.14.5/lib/python3.14/site-packages/...`.

A metadata file that is a symlink is followed only under these conditions:
- It resolves to a regular file inside the real location of one of the active
  interpreter's prefixes (`sys.prefix`, `sys.base_prefix`, `sys.exec_prefix`,
  `sys.base_exec_prefix`) or site directories (`site.getsitepackages()`).
  Homebrew's keg `site-packages` is one of them.
- The target passes the ordinary checks: no-follow open, regular file, size
  limit, generation recheck.
- The link and its resolution are unchanged after the read.

Everything else stays refused:
- a link leaving the installation (`metadata_link_outside_installation`);
- a dangling link (`metadata_unavailable`);
- a link to a FIFO or directory (`unsafe_metadata_file`);
- a symlinked `.dist-info` directory.

Followed links are reported, not hidden:
- receipts gain `link`, the real target; it is omitted for ordinary files, so
  their fingerprints do not change;
- registrations list them as `links`, and discovery reports them as
  `installed_links`.

They are not issues, so they do not make discovery incomplete.

An incomplete installed scan still blocks selecting every provider, including a
bundled one. An unreadable distribution might register an entry point meant to
replace that provider, so absence cannot be proven. Failing closed keeps
selection safe; the remedy is to repair or remove the unreadable distribution.

Files are rechecked for identity/content changes during capture. Observably
changed metadata discards that distribution; a changed outer location discards
its partial results. Descriptors close on all ordinary success/error paths.
Structured issues include `invalid_provider_registration`, `invalid_object_target`,
`invalid_entry_point_extras`, `invalid_entry_point_metadata`,
`distribution_identity_missing`, `invalid_distribution_metadata`,
`metadata_directory_unavailable`, `metadata_unavailable`, `metadata_link_outside_installation`, `metadata_too_large`,
`unsafe_metadata_file`, `metadata_changed`, `metadata_root_changed`,
`metadata_root_unavailable`, `metadata_archive_unavailable`,
`duplicate_archive_metadata`, `too_many_metadata_entries`, and invalid/unsupported
search-path conditions. Invalid-Unicode filesystem paths use a reversible ASCII
representation in diagnostics rather than emitting non-UTF-8 JSON; malformed
metadata/interpreter path locations are explicit issues. Raw exception text is
not exposed as a diagnostic.

`complete` is false when any installed-discovery issue is present. The combined
report exposes `installed_environment`, `installed_issues` and `installed_complete`;
its overall completeness includes both file and installed observations. Omission
of installed capture is distinguishable from a successful empty capture. Missing
ordinary `sys.path` entries (including Python's customary absent stdlib ZIP) are
ignored; unreadable existing locations are not mistaken for empty success.

Reports are detached JSON-ready data, not live `Distribution`, `EntryPoint` or
tracker objects. A captured result does not change with subsequent environment,
filesystem or policy edits. Each new call rereads metadata; there is no persistent
cache. Paths, registration strings and requirements are data: human presenters
must escape them, not print raw terminal controls.

These checks are not a sandbox, an atomic filesystem snapshot, a global CPU/memory
budget or a timeout for a stalled filesystem/ZIP directory operation. Already-run
Python startup hooks are outside discovery's boundary. Later trust/execution must
verify what is actually loaded, including imports and dependency expansion.

## Verification

```bash
python3 scripts/test.py --pattern 'test_provider_entry_points*.py'
# Full regression checkpoint only; follow the scope policy in TESTING.md.
python3 scripts/test.py
```

`tests/test_provider_entry_points.py` covers exact group/name/target validation,
duplicate installations, identity/fingerprint changes, metadata mutation, special
files, limits, ZIP and legacy inputs, immutable reports, captured environment,
no imports/finders/processes/network, and preservation of the bundled/file roots.

`tests/provider_entry_points_scenario.py` builds two real tiny provider wheels in
test setup and installs them with `--no-index --no-deps` into a disposable target
interpreter. The same scenario runs with copied source, a fresh/reused wrapper
and an isolated queuetie wheel built from its verified source distribution.
It checks absent/present/duplicate registrations, declared-but-uninstalled
dependencies, a malformed installed registration, and an actual second interpreter
where neither provider is installed. Discovery's no-load guard has a positive
control; a separate explicit import demonstrates that the real installed provider
would write a sentinel if loaded. This discovery-only scenario uses explicit
`--model-validation skip` for structural task authoring. Policy-controlled
authoring is separately covered by [16.01](MODEL-VALIDATION.md).

## Primary references

- [Python distribution metadata API](https://docs.python.org/3.13/library/importlib.metadata.html)
- [PyPA entry-point metadata specification](https://packaging.python.org/en/latest/specifications/entry-points/)

The above references describe the metadata mechanism. Queuetie's stricter provider
identifier/object shape, duplicate policy, resource bounds and trust semantics are
its own consumer contract.

## Selection handoff (15.04)

The [provider registry](PROVIDER-REGISTRY.md) now consumes combined file and
installed snapshots. It retains location/registration IDs and requires explicit
host authorization for external candidates. It reports ambiguity rather than
choosing by distribution or path order. Bindings identify exact candidates but do
not grant trust; stale bindings never fall back. No installed provider is loaded
by registry construction or inspection. Captured artifact approval and dependency
verification remain 15.05/14.05 responsibilities.
