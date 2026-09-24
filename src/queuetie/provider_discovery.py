"""Metadata-only provider discovery anchored to the running installation.

The bundled root cannot be replaced by caller roots, CWD, project configuration,
package __path__, or an environment variable. Discovery never imports the plugin
package, reads provider source, validates an interface, or authorizes execution.

Only the installation-relative directory gets bundled origin/trust classification.
That classification assumes the running installation is trusted; it is NOT a
code signature or a captured-artifact approval. Registry selection, fingerprints,
external location policy and execution are separate later layers.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import os
from pathlib import Path
import stat
from typing import Iterable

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

    def as_dict(self) -> dict:
        return dict(path=self.path, source=self.source, required=self.required,
                    status=self.status,
                    issues=[dict(code=i.code, path=i.path) for i in self.issues])


@dataclass(frozen=True, slots=True)
class ProviderDiscovery:
    package_directory: str
    roots: tuple[DiscoveryRoot, ...]
    candidates: tuple[ProviderCandidate, ...]

    @property
    def complete(self) -> bool:
        # Empty and missing are intentionally distinguishable. No partial scan
        # may be mistaken for a successful empty registry or trigger fallback.
        return all(root.status == 'ok' for root in self.roots)

    def as_dict(self) -> dict:
        """Return detached, JSON-ready data; no live filesystem/registry objects."""
        return dict(package_directory=self.package_directory, complete=self.complete,
                    roots=[root.as_dict() for root in self.roots],
                    candidates=[candidate.as_dict() for candidate in self.candidates])


def bundled_provider_directory() -> Path:
    """Return the mandatory path without importing or inspecting its contents."""
    return _PACKAGE_DIRECTORY / BUNDLED_DIRECTORY_NAME


def _absolute_root(value: str | os.PathLike[str]) -> Path:
    text = os.fspath(value)
    if (type(text) is not str or not text or '\0' in text
            or any(0xd800 <= ord(c) <= 0xdfff for c in text)):
        raise ValueError('provider roots must be absolute Unicode filesystem paths')
    path = Path(text)
    if not path.is_absolute() or '..' in path.parts:
        raise ValueError('provider roots must be absolute without parent traversal')
    # Do not follow the final component. Symlink roots are reported, not followed
    # (and an external alias must never acquire bundled classification).
    return path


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
        parent_fd = os.open(root.parent, flags)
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
        parent_final = os.stat(root.parent, follow_symlinks=False)
        if (not stat.S_ISDIR(final.st_mode) or not stat.S_ISDIR(parent_final.st_mode)
                or _identity(final) != _identity(opened)
                or _identity(parent_final) != _identity(parent_stat)
                or _generation(opened) != _generation(after)):
            return failed('root_changed', 'changed')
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


def discover_providers(*, additional_roots: Iterable[str | os.PathLike[str]] = (),
                       disabled_providers: Iterable[str] = ()) -> ProviderDiscovery:
    """Always enumerate the bundled root, then explicit absolute file roots.

    Additional roots are a low-level composition seam, all untrusted. XDG/user/
    project path expansion, entry points, selection, config loading and trust
    administration are NOT implemented here. There is deliberately no option to
    disable/remove/replace bundled discovery. Disabling a provider only annotates
    its candidates, including bundled ones. Nothing here imports provider code.
    """
    if isinstance(additional_roots, (str, bytes, os.PathLike)):
        raise ValueError('additional roots must be an iterable of absolute paths')
    extras = {_absolute_root(root) for root in additional_roots}
    disabled = _disabled(disabled_providers)
    bundled = bundled_provider_directory()
    extras.discard(bundled)
    requests = [(bundled, 'bundled'), *((root, 'file') for root in sorted(extras))]
    roots = []
    candidates = []
    for root, source in requests:
        report, found = _scan(root, source, disabled)
        roots.append(report)
        candidates.extend(found)
    return ProviderDiscovery(str(_PACKAGE_DIRECTORY), tuple(roots), tuple(candidates))


__all__ = ['BUNDLED_DIRECTORY_NAME', 'DiscoveryIssue', 'ProviderCandidate',
           'DiscoveryRoot', 'ProviderDiscovery', 'bundled_provider_directory', 'discover_providers']
