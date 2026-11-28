"""Metadata-only provider discovery anchored to the running installation.

The bundled root cannot be replaced by caller roots, CWD, project configuration,
package __path__, or an environment variable. Discovery never imports the plugin
package, reads provider source, validates an interface, or authorizes execution.

Only the installation-relative directory gets bundled origin/trust classification.
That classification assumes the running installation is trusted; it is NOT a
code signature or a captured-artifact approval. Registry selection, fingerprints,
external trust policy and execution are separate later layers.

File locations are explicitly captured before discovery. Capture supplies the
XDG default and project-relative expansion; it never parses configuration files.
Neither importing this module nor ordinary tracker operations scan providers.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import errno
import hashlib
import os
from pathlib import Path
import stat
from collections.abc import Iterable, Mapping
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .provider_entry_points import EntryPointCandidate, InstalledProviderRegistrations

from .model_overrides import PROVIDER

# Capture the actual runtime module location once. Never resolve a plugin module
# name (find_spec/resources/import_module could run its package initializer).
_PACKAGE_DIRECTORY = Path(__file__).resolve().parent
BUNDLED_DIRECTORY_NAME = 'provider_plugins'


@dataclass(frozen=True, slots=True)
class DiscoveryIssue:
    code: str
    path: str


@dataclass(frozen=True, slots=True)
class FileProviderLocation:
    """An untrusted external location, captured before directory enumeration."""

    path: str
    scope: str
    requested_path: str
    resolution_error: str | None = None

    def __post_init__(self):
        if type(self.path) is not str or type(self.requested_path) is not str:
            raise ValueError('captured paths must be strings')
        _absolute_root(self.path)
        _absolute_root(self.requested_path)
        if type(self.scope) is not str or self.scope not in {'user', 'project', 'additional'}:
            raise ValueError('file provider scope must be user, project or additional')
        if (self.resolution_error is not None and (type(self.resolution_error) is not str
                or self.resolution_error not in {'symlink_loop', 'root_unavailable', 'project_escape'})):
            raise ValueError('invalid provider location resolution error')

    def as_dict(self) -> dict:
        return dict(path=self.path, scope=self.scope, requested_path=self.requested_path,
                    resolution_error=self.resolution_error)


@dataclass(frozen=True, slots=True)
class FileProviderLocations:
    """Immutable captured inputs, not a registry, trust token or filesystem snapshot."""

    project_root: str | None
    roots: tuple[FileProviderLocation, ...]
    issues: tuple[DiscoveryIssue, ...] = ()

    def __post_init__(self):
        if self.project_root is not None:
            if type(self.project_root) is not str:
                raise ValueError('captured project root must be a string')
            _absolute_root(self.project_root)
        if type(self.roots) is not tuple or any(type(r) is not FileProviderLocation for r in self.roots):
            raise ValueError('captured roots must be a tuple of file provider locations')
        if type(self.issues) is not tuple or any(type(i) is not DiscoveryIssue for i in self.issues):
            raise ValueError('captured issues must be a tuple of discovery issues')

    def as_dict(self) -> dict:
        return dict(project_root=self.project_root, roots=[r.as_dict() for r in self.roots],
                    issues=[dict(code=i.code, path=i.path) for i in self.issues])


@dataclass(frozen=True, slots=True)
class ProviderCandidate:
    """A location, not a loaded plugin, validated specification or permission.

    candidate_id is stable for the origin and absolute location, not contents.
    A disabled candidate stays visible and retains its origin classification.
    """

    candidate_id: str
    provider_id: str
    source: str
    root: str
    path: str
    trust: str
    disabled: bool

    def as_dict(self) -> dict:
        return {name: getattr(self, name) for name in self.__dataclass_fields__}


@dataclass(frozen=True, slots=True)
class DiscoveryRoot:
    path: str
    source: str
    required: bool
    status: str
    issues: tuple[DiscoveryIssue, ...] = ()
    locations: tuple[FileProviderLocation, ...] = ()

    def as_dict(self) -> dict:
        return dict(path=self.path, source=self.source, required=self.required,
                    status=self.status,
                    issues=[dict(code=i.code, path=i.path) for i in self.issues],
                    locations=[location.as_dict() for location in self.locations])


@dataclass(frozen=True, slots=True)
class ProviderDiscovery:
    package_directory: str
    roots: tuple[DiscoveryRoot, ...]
    candidates: tuple[ProviderCandidate | EntryPointCandidate, ...]
    location_issues: tuple[DiscoveryIssue, ...] = ()
    project_root: str | None = None
    installed: InstalledProviderRegistrations | None = None

    @property
    def complete(self) -> bool:
        # Empty and missing are intentionally distinguishable. No partial scan
        # may be mistaken for a successful empty registry or trigger fallback.
        return (all(root.status == 'ok' for root in self.roots)
                and not any(issue.code == 'user_home_unavailable' for issue in self.location_issues)
                and (self.installed is None or self.installed.complete))

    def as_dict(self) -> dict:
        """Return detached, JSON-ready data; no live filesystem/registry objects."""
        return dict(package_directory=self.package_directory, complete=self.complete,
                    roots=[root.as_dict() for root in self.roots],
                    candidates=[candidate.as_dict() for candidate in self.candidates],
                    location_issues=[dict(code=i.code, path=i.path) for i in self.location_issues],
                    project_root=self.project_root,
                    installed_environment=self.installed.environment.as_dict() if self.installed else None,
                    installed_issues=[i.as_dict() for i in self.installed.issues] if self.installed else [],
                    installed_complete=self.installed.complete if self.installed else None,
                    # Followed in-installation metadata links (44.12), shown only when present.
                    **({'installed_links': [dict(link=l, target=t) for l, t in self.installed.links]}
                       if self.installed and self.installed.links else {}))


def bundled_provider_directory() -> Path:
    """Return the mandatory path without importing or inspecting its contents."""
    return _PACKAGE_DIRECTORY / BUNDLED_DIRECTORY_NAME


def _absolute_root(value: str | os.PathLike[str]) -> Path:
    try:
        text = os.fspath(value)
    except TypeError as error:
        raise ValueError('provider roots must be Unicode filesystem paths') from error
    if (type(text) is not str or not text or '\0' in text
            or any(0xd800 <= ord(c) <= 0xdfff for c in text)):
        raise ValueError('provider roots must be absolute Unicode filesystem paths')
    path = Path(text)
    if not path.is_absolute() or '..' in path.parts:
        raise ValueError('provider roots must be absolute without parent traversal')
    # Do not follow the final component. Symlink roots are reported, not followed
    # (and an external alias must never acquire bundled classification).
    return path


def _root_values(values: Iterable[str | os.PathLike[str]], name: str) -> tuple:
    if isinstance(values, (str, bytes, os.PathLike)):
        raise ValueError(f'{name} must be an iterable of paths')
    try:
        return tuple(values)
    except TypeError as error:
        raise ValueError(f'{name} must be an iterable of paths') from error


def _capture_location(path: Path, scope: str) -> FileProviderLocation:
    # Resolve only the parent. Never follow a final provider-directory symlink.
    # A parent alias is a finite path lookup, not recursive directory traversal.
    # Scanning subsequently reopens every canonical component without following
    # links, so a new symlink cannot redirect this captured location.
    try:
        resolved = path.parent.resolve(strict=False) / path.name
        return FileProviderLocation(str(resolved), scope, str(path))
    except (OSError, RuntimeError) as error:
        # pathlib used RuntimeError for link loops before Python 3.13.
        code = 'symlink_loop' if isinstance(error, RuntimeError) or error.errno == errno.ELOOP else 'root_unavailable'
        return FileProviderLocation(str(path), scope, str(path), code)


def _usable_absolute(value: object) -> Path | None:
    if type(value) is not str or not value:
        return None
    try:
        return _absolute_root(value)
    except ValueError:
        return None


def capture_file_locations(*, project_root: str | os.PathLike[str] | None = None,
                           project_roots: Iterable[str | os.PathLike[str]] = (),
                           additional_roots: Iterable[str | os.PathLike[str]] = (),
                           environ: Mapping[str, str] | None = None,
                           home: str | os.PathLike[str] | None = None,
                           include_user: bool = True) -> FileProviderLocations:
    """Capture user and project provider paths without reading any provider files.

    XDG_CONFIG_HOME/queuetie/providers defaults to HOME/.config/queuetie/providers.
    Unset, empty or invalid XDG settings use the fallback; invalid nonempty values
    receive an issue. Missing/invalid HOME uses the current POSIX account home,
    never CWD. ``home`` is an explicit fallback override. Project roots are
    relative to the supplied absolute project root, or explicitly absolute;
    additional roots must be absolute. No ~, variable, glob or shell expansion.

    Canonical parent aliases are captured once. Final directory symlinks remain
    visible unsafe roots. Nothing is created, imported, installed or approved.
    Config-file loading/precedence and deliberate user-directory trust are later
    responsibilities; every resulting file location remains untrusted.
    """
    if type(include_user) is not bool:
        raise ValueError('include_user must be a boolean')
    if environ is not None and not isinstance(environ, Mapping):
        raise ValueError('environ must be a mapping')
    env = dict(os.environ if environ is None else environ)
    project_values = _root_values(project_roots, 'project roots')
    extra_values = _root_values(additional_roots, 'additional roots')
    fallback_home = _absolute_root(home) if home is not None else None
    anchor = _absolute_root(project_root) if project_root is not None else None
    if anchor is not None:
        try:
            anchor = anchor.resolve(strict=False)
        except (OSError, RuntimeError) as error:
            raise ValueError('cannot capture project root') from error
    issues: list[DiscoveryIssue] = []
    locations: list[FileProviderLocation] = []
    if include_user:
        value = env.get('XDG_CONFIG_HOME')
        config = _usable_absolute(value)
        if config is None:
            if value not in (None, ''):
                # Keep no arbitrary non-string object or credential environment.
                issues.append(DiscoveryIssue('ignored_xdg_config_home', 'XDG_CONFIG_HOME'))
            if fallback_home is None:
                home_value = env.get('HOME')
                fallback_home = _usable_absolute(home_value)
                if home_value not in (None, '') and fallback_home is None:
                    issues.append(DiscoveryIssue('ignored_home', 'HOME'))
            if fallback_home is None:
                import pwd
                try:
                    fallback_home = _usable_absolute(pwd.getpwuid(os.getuid()).pw_dir)
                except (KeyError, OSError):
                    fallback_home = None
            if fallback_home is not None:
                config = fallback_home / '.config'
            else:
                issues.append(DiscoveryIssue('user_home_unavailable', 'HOME'))
        if config is not None:
            locations.append(_capture_location(config / 'queuetie' / 'providers', 'user'))
    for value in project_values:
        try:
            text = os.fspath(value)
        except TypeError as error:
            raise ValueError('project roots must be Unicode filesystem paths') from error
        if (type(text) is not str or not text or '\0' in text
                or any(0xd800 <= ord(c) <= 0xdfff for c in text) or '..' in Path(text).parts):
            raise ValueError('project roots must be nonempty paths without parent traversal')
        path = Path(text)
        if not path.is_absolute():
            if anchor is None:
                raise ValueError('relative provider roots require a captured absolute project root')
            path = anchor / path
        location = _capture_location(path, 'project')
        if not Path(text).is_absolute() and not Path(location.path).is_relative_to(anchor):
            location = replace(location, path=str(path), resolution_error='project_escape')
        locations.append(location)
    locations.extend(_capture_location(_absolute_root(value), 'additional') for value in extra_values)
    return FileProviderLocations(str(anchor) if anchor is not None else None,
                                 tuple(sorted(set(locations), key=lambda r: (r.path, r.scope, r.requested_path))),
                                 tuple(issues))


class _UnsafeAncestor(OSError):
    pass


class _ChangedAncestor(OSError):
    pass


def _open_directory_no_follow(path: Path) -> int:
    """Open an absolute canonical directory without following any ancestor link.

    Only a current and next descriptor are held while walking path components;
    this is not a search and does not read directory contents. The caller owns
    the returned descriptor. Reopening after scanning detects replaced ancestors.
    """
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
    fd = os.open(path.anchor, flags)
    try:
        for part in path.parts[1:]:
            info = os.stat(part, dir_fd=fd, follow_symlinks=False)
            if stat.S_ISLNK(info.st_mode):
                raise _UnsafeAncestor('symlink ancestor')
            next_fd = os.open(part, flags, dir_fd=fd)
            try:
                if _identity(info) != _identity(os.fstat(next_fd)):
                    raise _ChangedAncestor('changed ancestor')
            except BaseException:
                os.close(next_fd)
                raise
            os.close(fd)
            fd = next_fd
        result, fd = fd, None
        return result
    finally:
        if fd is not None:
            os.close(fd)


def _disabled(values: Iterable[str]) -> frozenset[str]:
    if isinstance(values, (str, bytes)):
        raise ValueError('disabled providers must be an iterable of identifiers')
    captured = tuple(values)
    if any(type(value) is not str or PROVIDER.fullmatch(value) is None for value in captured):
        raise ValueError('disabled providers must be native provider identifiers')
    return frozenset(captured)


def _identity(value: os.stat_result) -> tuple[int, int]:
    return value.st_dev, value.st_ino


def _generation(value: os.stat_result) -> tuple[int, int, int, int]:
    return (*_identity(value), value.st_mtime_ns, value.st_ctime_ns)


def _scan(root: Path, source: str, disabled: frozenset[str]) -> tuple[DiscoveryRoot, tuple[ProviderCandidate, ...]]:
    """Use a pinned directory, no-follow metadata and fail-closed scan results.

    Both the parent and final root must remain the directories actually scanned.
    This rejects root replacement during listing; it does not freeze file bytes
    or promise race-free later execution. Selection must capture/check code then.
    """
    required = source == 'bundled'
    root_name = root.name or '.'
    status = 'ok'
    issues: list[DiscoveryIssue] = []
    candidates: list[ProviderCandidate] = []
    parent_fd = root_fd = None

    def failed(code: str, state: str) -> tuple[DiscoveryRoot, tuple[ProviderCandidate, ...]]:
        return DiscoveryRoot(str(root), source, required, state,
                             (DiscoveryIssue(code, str(root)),)), ()

    try:
        # O_DIRECTORY refuses regular files/FIFOs without opening them for input.
        # O_NOFOLLOW forbids a lookalike directory substituted at the final hop.
        flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
        parent_fd = _open_directory_no_follow(root.parent)
        parent_stat = os.fstat(parent_fd)
        before = os.stat(root_name, dir_fd=parent_fd, follow_symlinks=False)
        if stat.S_ISLNK(before.st_mode):
            return failed('symlink_root', 'unsafe')
        if not stat.S_ISDIR(before.st_mode):
            return failed('not_directory', 'unsafe')
        root_fd = os.open(root_name, flags, dir_fd=parent_fd)
        opened = os.fstat(root_fd)
        if _identity(before) != _identity(opened):
            return failed('root_changed', 'changed')
        with os.scandir(root_fd) as entries:
            for entry in entries:
                name = entry.name
                if not name.endswith('.py') or PROVIDER.fullmatch(name[:-3]) is None:
                    continue
                path = root / name
                try:
                    info = os.stat(name, dir_fd=root_fd, follow_symlinks=False)
                except OSError:
                    issues.append(DiscoveryIssue('candidate_unavailable', str(path)))
                    status = 'incomplete'
                    continue
                if not stat.S_ISREG(info.st_mode):
                    code = 'symlink_candidate' if stat.S_ISLNK(info.st_mode) else 'non_regular_candidate'
                    issues.append(DiscoveryIssue(code, str(path)))
                    continue
                # This is a location identity only, not a source-code digest.
                identifier = source + ':' + hashlib.sha256(os.fsencode(str(path))).hexdigest()
                candidates.append(ProviderCandidate(identifier, name[:-3], source, str(root),
                                                     str(path), 'bundled' if required else 'untrusted',
                                                     name[:-3] in disabled))
        after = os.fstat(root_fd)
        final = os.stat(root_name, dir_fd=parent_fd, follow_symlinks=False)
        final_parent_fd = _open_directory_no_follow(root.parent)
        try:
            parent_final = os.fstat(final_parent_fd)
        finally:
            os.close(final_parent_fd)
        if (not stat.S_ISDIR(final.st_mode) or not stat.S_ISDIR(parent_final.st_mode)
                or _identity(final) != _identity(opened)
                or _identity(parent_final) != _identity(parent_stat)
                or _generation(opened) != _generation(after)):
            return failed('root_changed', 'changed')
    except _ChangedAncestor:
        return failed('root_changed', 'changed')
    except _UnsafeAncestor:
        return failed('symlink_ancestor' if root_fd is None else 'root_changed',
                      'unsafe' if root_fd is None else 'changed')
    except FileNotFoundError:
        return failed('root_missing' if root_fd is None else 'root_changed',
                      'missing' if root_fd is None else 'changed')
    except NotADirectoryError:
        return failed('not_directory', 'unsafe')
    except OSError:
        # No arbitrary exception text enters diagnostics (paths remain data).
        return failed('root_unavailable', 'unavailable')
    finally:
        if root_fd is not None:
            os.close(root_fd)
        if parent_fd is not None:
            os.close(parent_fd)
    if status != 'ok':
        candidates.clear()
    return (DiscoveryRoot(str(root), source, required, status,
                          tuple(sorted(issues, key=lambda i: (i.path, i.code)))),
            tuple(sorted(candidates, key=lambda c: (c.provider_id, c.path))))


def discover_providers(*, file_locations: FileProviderLocations | None = None,
                       entry_points: InstalledProviderRegistrations | None = None,
                       additional_roots: Iterable[str | os.PathLike[str]] = (),
                       disabled_providers: Iterable[str] = ()) -> ProviderDiscovery:
    """Enumerate the mandatory bundled root and explicit, captured file locations.

    Pass capture_file_locations(...) to opt into the XDG default and configured
    project locations. With no captured locations this low-level service retains
    its bundled/explicit-only behavior and never reads ambient settings. Native
    TOML/CLI precedence belongs to the later configuration adapter. All file
    candidates are untrusted, including user-owned files. Nothing here imports,
    selects, approves or executes provider code.
    Pass entry_points=capture_entry_points() to include the active interpreter's
    immutable installed-registration capture. It never removes the bundled root.
    """
    if file_locations is not None and type(file_locations) is not FileProviderLocations:
        raise ValueError('file_locations must be captured file provider locations')
    if entry_points is not None:
        from .provider_entry_points import InstalledProviderRegistrations
        if type(entry_points) is not InstalledProviderRegistrations:
            raise ValueError('entry_points must be captured installed provider registrations')
    extras = _root_values(additional_roots, 'additional roots')
    disabled = _disabled(disabled_providers)
    locations = list(file_locations.roots if file_locations is not None else ())
    locations.extend(_capture_location(_absolute_root(root), 'additional') for root in extras)
    bundled = bundled_provider_directory()
    grouped: dict[Path, list[FileProviderLocation]] = {}
    # Location identities deliberately do not depend on origin policy or inode.
    # Parent aliases resolve once at capture; final-root and candidate symlinks
    # remain non-candidates. Hard-linked files at different paths remain distinct.
    for location in locations:
        grouped.setdefault(Path(location.path), []).append(location)
    requests = [(bundled, 'bundled'), *((root, 'file') for root in sorted(grouped) if root != bundled)]
    roots = []
    candidates = []
    seen = set()
    for root, source in requests:
        origins = tuple(sorted(set(grouped.get(root, ()) if source != 'bundled' else ()),
                               key=lambda r: (r.scope, r.requested_path, r.resolution_error or '')))
        # A bad external request must not suppress the unconditional bundled scan.
        errors = [r.resolution_error for r in origins if r.resolution_error is not None]
        if source != 'bundled' and errors:
            code = sorted(errors)[0]
            report = DiscoveryRoot(str(root), source, False,
                                   'unsafe' if code in {'symlink_loop', 'project_escape'} else 'unavailable',
                                   (DiscoveryIssue(code, str(root)),))
            found = ()
        else:
            report, found = _scan(root, source, disabled)
        roots.append(replace(report, locations=origins))
        for candidate in found:
            if candidate.candidate_id not in seen:
                seen.add(candidate.candidate_id)
                candidates.append(candidate)
    if entry_points is not None:
        # Never deduplicate by provider or distribution name, or choose a winner.
        candidates.extend(replace(c, disabled=c.provider_id in disabled) for c in entry_points.candidates)
    return ProviderDiscovery(str(_PACKAGE_DIRECTORY), tuple(roots), tuple(candidates),
                             file_locations.issues if file_locations is not None else (),
                             file_locations.project_root if file_locations is not None else None, entry_points)


__all__ = ['BUNDLED_DIRECTORY_NAME', 'DiscoveryIssue', 'ProviderCandidate',
           'DiscoveryRoot', 'ProviderDiscovery', 'FileProviderLocation', 'FileProviderLocations',
           'capture_file_locations', 'bundled_provider_directory', 'discover_providers']
