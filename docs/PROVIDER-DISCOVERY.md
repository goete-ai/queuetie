# Bundled provider discovery

**Implemented owner: 15.01.** Queuetie now has an internal, explicit,
metadata-only discovery service and a conventional first-party package:

```text
src/queuetie/provider_plugins/
    __init__.py
    codex.py
    claude.py
    grok.py
    kimi.py
    deepseek.py
    # Each provider also has a .provider.json and *_data/ resources.
```

The installed equivalent is `queuetie/provider_plugins/` next to the running
`provider_discovery.py` module. All five [first-party implementations](NATIVE-MODELS.md#five-grammars-not-a-universal-model-language)
ship together; there are no placeholder providers. Their declared data lives in
non-candidate subdirectories. [Configuration](CONFIG.md) cannot hide the bundled
root, and [authoring guidance](PROVIDER-AUTHORING.md) explains additional plugins.

## Mandatory installation root

`queuetie.provider_discovery.discover_providers()` always includes the bundled
root as its first, required root. It is anchored once to the resolved location
of the running queuetie module, not to the command's working directory, project
root, executable path, HOME, XDG settings, environment overrides, plugin module
names, or a mutable package `__path__`. There is no `include_bundled=False`,
replacement-root argument, or configuration switch that can remove this root.
A symlink used to reach the source installation resolves to that installation.

The root remains in the report when empty, absent, unreadable, or unsafe. Missing
is not empty success: `complete` is false and the root reports `missing` with
`root_missing`. No project directory is substituted. A moved/modified installation
should be inspected through a new invocation, not a stale long-lived process.

Importing this service performs no candidate enumeration. Ordinary status,
planning, completion, restoration, comparison, help and static completion
commands neither invoke it nor load provider plugins. Explicit pair authoring
under auto/required and opt-in resolved reads/checks do use it. Raw overrides still work
without a provider candidate or validator. The native configuration adapter and
[public provider CLI](PROVIDER-ADMINISTRATION.md) are implemented by 15.06–15.07.

## Internal callable interface

```python
from queuetie.provider_discovery import (
    bundled_provider_directory,
    discover_providers,
)

location = bundled_provider_directory()  # Path only; no scan or plugin import.
report = discover_providers(disabled_providers=("codex",))
assert report.roots[0].required
payload = report.as_dict()               # Detached, JSON-ready plain data.
```

`disabled_providers` contains native provider identifiers. Disabling annotates a
candidate; it does not hide it, change its ID or origin, or suppress scanning its
root. An absent disabled name does not fabricate a candidate. This input is a
captured caller policy, not configuration-file loading or execution authorization.

`additional_roots` is a low-level composition seam taking an iterable of
explicit absolute Unicode filesystem paths. Those roots are appended after the
mandatory installation root and always have `source: "file"` and
`trust: "untrusted"`. Callers cannot label them bundled. Resolved parent aliases and repeated paths are
deduplicated, and the explicit bundled path cannot be added a second time.
Additional roots and their results are sorted deterministically, independent of
caller order. Relative paths, parent traversal and NUL/surrogate path text are
rejected before scanning; paths are not expanded from shell syntax or environment
variables. Final-root symlinks are not followed. Task 15.02 supplies [captured file locations](PROVIDER-FILE-LOCATIONS.md)
for XDG/HOME defaults, project-relative expansion and resolved-candidate
deduplication. Pass `file_locations=capture_file_locations(...)` to this service;
without that explicit input it does not read ambient settings. Configuration-file
policy and stored trust remain separate. Task 15.03 supplies
[captured installed entry points](PROVIDER-ENTRY-POINTS.md). Pass
`entry_points=capture_entry_points()` to include that immutable snapshot; the
existing file-only call does not implicitly read installed metadata.

Combined candidates may also contain typed `EntryPointCandidate` records from
15.03; `as_dict()` exposes their registration and distribution metadata, and the
report adds `installed_environment`, `installed_issues`, and `installed_complete`.
Installed errors contribute to overall incompleteness, without suppressing the
mandatory bundled scan. No installed capture is distinct from an empty one.

Discovery reports all matching locations. It does not choose a provider, resolve
duplicates, grant/revoke approval, fingerprint code, turn a candidate into a
worker target, or start a worker. Task 15.04 adds the separate [binding/selection registry](PROVIDER-REGISTRY.md).
Stored trust and runtime resolution retain their owners in 15.05–15.06 and 14.05.

## Candidates and data records

A candidate is an ordinary non-symlink file named `<provider_id>.py`, where the
stem matches the existing native identifier grammar `[a-z][a-z0-9_-]{0,63}`.
`__init__.py`, underscore-prefixed helpers, non-Python files, invalid identifiers,
and nested package contents are not candidates. There is no recursive search.
Valid candidate filenames are reported even if their contents have invalid
syntax, a missing dependency, a missing `plugin` export, or print/raise at import.
The loader/interface contract, not discovery, checks those facts later.

The frozen records expose:

| Record | Fields |
| --- | --- |
| `ProviderDiscovery` | `package_directory`, ordered `roots`, ordered `candidates`, `project_root`, `location_issues`, optional `installed` capture, computed `complete` |
| `DiscoveryRoot` | `path`, `source`, `required`, `status`, ordered `issues`, captured `locations` |
| `ProviderCandidate` | `candidate_id`, `provider_id`, `source`, `root`, `path`, `trust`, `disabled` |
| `DiscoveryIssue` | stable `code`, data-only `path` |

Candidate IDs are `source:SHA256(absolute-location-filesystem-bytes)`. They identify
a location, **not a content hash, signature, plugin version, or approval**. They
remain stable when content or disabled policy changes; moving the installation
changes the location identity. A bundled and a project lookalike cannot share an
ID. Full executable artifact/dependency identities are later responsibilities.

Each call captures a fresh immutable result. A previously returned result is not
updated by a later filesystem or policy change. `as_dict()` allocates detached
containers; modifying them cannot modify the captured records. Results do not
contain speculative API/model/version metadata, tracker objects, or secrets from
the environment. Paths remain exact data: a human presenter must escape them
rather than print raw terminal controls. There is no persistent discovery cache.

## Filesystem observations and failures

The POSIX scanner opens directories using `O_DIRECTORY` and `O_NOFOLLOW`, enumerates
through a pinned directory descriptor, and uses no-follow metadata checks. Task
15.02 also walks each canonical ancestor with directory-only no-follow opens and
reopens the canonical parent after enumeration to detect replaced ancestors. It
never opens a provider file for reading or executes package initialization.
Sockets, FIFOs, directories named like `.py` files and symlink candidates are not
followed. Their `symlink_candidate` or `non_regular_candidate` issues remain
visible, while valid regular candidates may still be listed.

A symlink root is `unsafe/symlink_root`; a non-directory is
`unsafe/not_directory`. Permission and other filesystem failures are
`unavailable/root_unavailable`. A failed candidate stat is
`incomplete/candidate_unavailable`. If the root/parent is replaced or directory
membership observably changes during enumeration, the result is
`changed/root_changed`. An incomplete/failed root returns no partial candidates
that could be mistaken for a complete registry. Unaffected other roots can still
be reported. All acquired directory descriptors are closed on success and error.
Raw exception messages are not inserted into diagnostics.

These are observations, not an atomic filesystem snapshot or a security sandbox.
Discovery does not freeze source bytes; same-name content changes do not change
registration identity. The later approval/selection/load path must capture and
verify executable artifacts at its own boundary. Non-cooperating changes after
discovery and OS/filesystem stalls are not solved by directory enumeration.

## Bundled trust boundary

Only the directory beside the **running** installation has bundled classification.
A project named `queuetie`, a matching `src/queuetie/provider_plugins` tree, an
extra directory, or a planted entry in `sys.modules` cannot acquire it. Replacing
the real bundled directory with a symlink does not inherit bundled trust.

`trust: "bundled"` describes installation ownership, not independent proof that a
publisher signed a file. The running installation and those who can modify its
code are already trusted. A compromised installation cannot be secured by a
Python discovery module in that same installation. Explicit additional roots are
untrusted even when their names match first-party providers. The discovery record
is not an approval token accepted by the worker, and grants no execution on its
own. Stored external trust and code fingerprints remain task 15.05.

## Verification

```bash
python3 scripts/test.py --pattern 'test_provider_discovery*.py'
python3 scripts/test.py --pattern test_distribution.py
# Full regression checkpoint only; follow the scope policy in TESTING.md.
python3 scripts/test.py
```

`test_provider_discovery.py` exercises immutable roots/results, disabled visibility,
no-import/no-source-read inspection, safe filenames, missing/unsafe/unreadable
roots, symlink and special files, changing roots/parents, deterministic explicit
root composition and descriptor cleanup. Error branches include controlled
filesystem faults without depending on whether the test runner is root.

`provider_discovery_scenario.py` runs the same six-case workflow from relocated
source, a symlinked source path, a fresh/reused wrapper interpreter, an actual
offline editable installation, and the installed wheel built from a verified
extracted source distribution. It uses only disposable installations and restores
all temporary candidate/initializer bytes. A positive-control import proves its
guard is live. Real existing CLI entry points use `--root` elsewhere while discovery
remains explicit. The wheel test also requires the new module and conventional
package to be included. No optional provider dependency or network is needed.

Supported source, default setuptools editable and unpacked wheel locations are
covered. ZIP-import installations are not claimed. This is Linux execution
qualification; Python 3.11 interpreter and macOS runs remain separate platform
requirements. Standard-library reference:
[POSIX directory and no-follow APIs](https://docs.python.org/3.11/library/os.html).
Packaging references: [src package discovery](https://setuptools.pypa.io/en/latest/userguide/package_discovery.html)
and [editable installations](https://setuptools.pypa.io/en/latest/userguide/development_mode.html).

## Native configuration adapter (15.06)

[Captured native settings](PROVIDER-CONFIGURATION.md) now supply optional user/project
file locations and entry-point switches while keeping this bundled root mandatory.
The adapter neither reads provider source nor grants authority. Public provider
commands are implemented by [15.07](PROVIDER-ADMINISTRATION.md).
