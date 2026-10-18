# Captured user and project file-provider locations

Task **15.02** extends [mandatory bundled discovery](PROVIDER-DISCOVERY.md) with
explicitly captured external file locations. It supplies the path/discovery
service, not the configuration-file adapter or a new CLI command. Native TOML
precedence remains 15.06, provider administration 15.07, and entry points 15.03.

## Capture, then enumerate

```python
from pathlib import Path
from queuetie.provider_discovery import capture_file_locations, discover_providers

# The caller supplies the absolute project root from its captured tracker/config
# snapshot. It is never inferred from the discovery process's current directory.
locations = capture_file_locations(
    project_root=Path('/work/my-project'),
    project_roots=('.queuetie/providers',),
    additional_roots=(Path('/opt/my-provider-files'),),
)
report = discover_providers(file_locations=locations)
payload = report.as_dict()
```

`capture_file_locations()` defaults to the XDG user directory, with no implicit
project search. `project_roots` are explicit project settings; relative entries
require `project_root`, while absolute entries can be supplied without a project.
`additional_roots` are explicit absolute caller locations. Disabling user lookup
with `include_user=False` never removes the bundled directory. `environ` and
`home` can provide captured caller inputs instead of ambient defaults.

The existing low-level `discover_providers()` without `file_locations` deliberately
remains bundled/explicit-absolute-only: it does not read ambient environment or
project settings on behalf of its caller. The configuration adapter will capture
locations and pass them to this same service. Importing the module does not scan
any directory. Ordinary tracker commands still do no provider discovery, loading,
validation or installation, and raw task overrides remain usable without plugins.

## User-directory policy

Use `$XDG_CONFIG_HOME/queuetie/providers` when `XDG_CONFIG_HOME` is a usable
absolute Unicode path. When unset or empty, use `$HOME/.config/queuetie/providers`.
Relative or otherwise unsupported nonempty XDG values are ignored with
`ignored_xdg_config_home`; they never become CWD-relative paths. The XDG absolute
path and default rules are defined by the
[XDG Base Directory Specification](https://specifications.freedesktop.org/basedir/latest/).
Queuetie's path policy additionally disallows parent-traversal components, NUL,
and surrogate code points in configured paths.

A supplied `home` overrides the fallback HOME input, not a valid XDG location.
Otherwise the captured `HOME` is used. Missing/empty/invalid HOME falls back to the
current POSIX account home; invalid nonempty HOME receives `ignored_home`. If no
usable home can be obtained, record `user_home_unavailable`, omit that unresolved
user request, and set the report's `complete` to false. Bundled and independently
configured roots are still enumerated. No fallback uses CWD or guesses `/tmp`.

A valid XDG location that is missing, unreadable or unsafe does **not** fall back
to a different home registry. The selected location is reported with its actual
status. No directories or files are created and no permissions are changed.
`XDG_CONFIG_DIRS`, system-wide plugin paths and recursive home/project searches
are outside this feature. No environment variables are retained in the report;
only resolved path requests and stable issue codes are stored.

## Exact path semantics

Paths can contain spaces, Unicode or terminal control characters. Those characters
remain data; human presenters must escape them. No shell, glob, tilde or variable
expansion is performed. Input strings must be nonempty Unicode filesystem paths;
bytes, NUL, surrogates and `..` components are rejected. Relative additional roots
are rejected rather than being interpreted relative to CWD. Invalid argument
shapes raise `ValueError` before enumeration.

Capture resolves the supplied project anchor and each provider directory's
**parent** once. This supports an intentionally selected symlinked project/home
and ordinary parent-directory aliases, including platform aliases such as `/tmp`.
The final provider directory is not resolved through a link. Relative project
requests may not escape the captured project through a parent symlink:
`project_escape` reports an unsafe request without scanning its target. An
explicit absolute project or additional path may name an external directory, but
never grants it trust.

Every subsequent scan walks the captured canonical path through no-follow,
directory-only file descriptors. A newly introduced ancestor symlink cannot
redirect it. The canonical parent is reopened after enumeration to detect
observable ancestor replacement, in addition to existing root and directory
membership checks. All descriptors are closed on success and failure.

A captured parent alias keeps referring to its original physical path if the
alias is retargeted later. Recapture is required to observe a newly selected
location. Capturing paths does not freeze directory membership or source bytes;
repeat scans can observe new ordinary files at those locations. Approval and
execution must still verify their own complete artifacts.

## Deduplication, origins, and trust

Repeated requests resolving to the same provider directory are scanned once.
Their distinct `user`, `project`, and `additional` origin requests remain in that
`DiscoveryRoot.locations` tuple. Each request records its resolved `path`
(or requested path for a refused/failed resolution), its absolute `requested_path`,
`scope`, and any `resolution_error`. Ordering is
stable and independent of input directory order. Caller lists, generators and
environment mappings are copied rather than retained live.

The bundled root is always first and cannot be replaced or removed. An external
request resolving to that exact root is redundant and cannot reclassify it or add
external policy to it. An external final symlink to that directory is instead
reported unsafe. Unrelated same-named project trees never acquire bundled origin.

Candidate IDs retain the existing `source:SHA256(location-filesystem-bytes)`
format, now using captured canonical locations for configured external roots.
They are not code digests, signatures or approval tokens. The same resolved file
is not returned twice; the same provider name in different directories is still
multiple candidates. Hard-linked files at distinct paths also remain distinct
locations because their path/dependency context can differ. Discovery does not
choose between these candidates; selection and bindings remain 15.04.

Every user, project and additional candidate has `source: "file"` and
`trust: "untrusted"`, including an owner-writable home directory. `disabled` only
annotates candidates; it never removes them or changes their IDs. Explicit
user-directory trust and project approval/revocation remain 15.05. There is no
self-approval option in path capture or discovery.

Rejected project escapes are separate failed requests; they cannot suppress an
independently configured valid user or additional directory at the escape target.
This matters even before the later registry's duplicate-selection policy exists.

## Filesystem and result contract

Only ordinary, non-symlink `<provider_id>.py` files with the native lowercase
identifier grammar are candidates. Helpers, invalid names, uppercase extensions,
nested packages, and nested directories are not searched. Final root links,
candidate links (including dangling links), sockets, FIFOs and directories named
`*.py` are never opened as source or executed. Unreadable **source contents** are
still discoverable when the containing directory and file metadata are readable;
loading is a separate action.

`FileProviderLocations`, `FileProviderLocation` and discovery records are frozen.
Their `as_dict()` methods return detached JSON-ready containers. `ProviderDiscovery`
now also exposes `project_root` and `location_issues`; `DiscoveryRoot` adds
`locations`. Existing candidate fields and source/trust meanings are unchanged.

Missing directories report `missing/root_missing`; empty readable directories
report `ok` with no candidates. Permission/I/O failures report
`unavailable/root_unavailable`, final root links `unsafe/symlink_root`, new
canonical ancestor links `unsafe/symlink_ancestor`, loops `unsafe/symlink_loop`
(or an unsafe ancestor observation when resolution cannot identify the loop),
and non-directories `unsafe/not_directory`. Relative project escapes report
`unsafe/project_escape`. Failed candidate metadata checks discard the affected
root's partial candidate list. Other roots remain observable.

`complete` means every requested root was successfully scanned and no user-home
lookup was unresolved. Thus a missing optional root makes the registry incomplete,
but does not invalidate task metadata or prevent reporting another root's
candidates. Ignored environment settings with a successful fallback are warnings,
not incompleteness. Raw exception messages and arbitrary environment contents
are not copied into reports.

These are local observations, not atomic filesystem snapshots, a filesystem-stall
watchdog, or a sandbox. Enumeration reads directory metadata but never provider
source, parses no provider syntax, installs no package and starts no worker.

## Reproduction and ownership

```bash
python3 scripts/test.py --pattern 'test_provider_file_locations*.py'
python3 scripts/test.py --pattern 'test_provider_discovery*.py'
python3 scripts/test.py --pattern test_distribution.py
# Full regression checkpoint only; follow the scope policy in TESTING.md.
python3 scripts/test.py
```

`test_provider_file_locations.py` covers fallback policy, captured CWD/environment,
valid/invalid inputs, overlapping origins, resolved aliases, duplicate providers,
hard links, symlink escapes and replacements, special files, no-source-read and
no-import tripwires, unavailable roots, partial scans and descriptor cleanup.
The sentinel test includes a positive control so absence of execution is not
inferred from a broken fixture.

`provider_file_locations_scenario.py` is shared by relocated source, a fresh/reused
wrapper, an actual offline editable installation, and the wheel built from a
verified extracted source distribution. It runs six discovery cases plus real
ordinary tracker commands, checks disabled visibility, escape isolation, detached
captured inputs, and a live provider-source-read guard. Package contents remain
unchanged throughout; fixtures are only in disposable external directories.

Existing 15.01 assertions and scenarios remain active. Linux execution evidence
belongs to this task's verification records; Python 3.11 interpreter and macOS
execution remain independent platform qualification tasks. No production provider
implementation is added here.
