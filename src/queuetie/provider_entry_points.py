"""Capture installed provider registrations, never load their Python objects.

Only filesystem/ZIP installation metadata on the active interpreter's sys.path
is examined. No import finder, .pth file, distribution hook or EntryPoint.load
is executed here. Metadata hashes are observations, not verified code or trust.
"""
from __future__ import annotations

from configparser import ConfigParser, Error as ConfigError
from dataclasses import dataclass, field
from email.parser import HeaderParser
from email.policy import default as email_policy
import errno
import hashlib
import importlib.metadata as metadata
import json
import keyword
import os
from pathlib import Path
import platform
import re
import stat
import sys
import zipfile

from .model_overrides import PROVIDER
from .provider_discovery import _open_directory_no_follow

ENTRY_POINT_GROUP = 'queuetie.providers'
METADATA_MAX_BYTES = 1024 * 1024
MAX_LOCATION_ENTRIES = 100000
_METADATA_FILES = ('entry_points.txt', 'METADATA', 'PKG-INFO', 'RECORD', 'SOURCES.txt', 'direct_url.json')
_NAME = re.compile(r'[A-Za-z0-9](?:[A-Za-z0-9._-]{0,126}[A-Za-z0-9])?\Z', re.ASCII)
_MODULE = r'[A-Za-z_][A-Za-z_0-9]*(?:\.[A-Za-z_][A-Za-z_0-9]*)*'
_TARGET = re.compile(rf'({_MODULE})[ \t]*:[ \t]*({_MODULE})(?:[ \t]*\[([^\[\]]*)\])?\Z', re.ASCII)


@dataclass(frozen=True, slots=True)
class EntryPointIssue:
    code: str
    location: str
    registration: str | None = None

    def as_dict(self) -> dict:
        return dict(code=self.code, location=self.location, registration=self.registration)


@dataclass(frozen=True, slots=True)
class InterpreterEnvironment:
    executable: str
    prefix: str
    base_prefix: str
    python_version: str
    implementation: str
    search_path: tuple[str, ...]

    def as_dict(self) -> dict:
        return dict(executable=self.executable, prefix=self.prefix, base_prefix=self.base_prefix,
                    python_version=self.python_version, implementation=self.implementation,
                    search_path=list(self.search_path))


@dataclass(frozen=True, slots=True)
class MetadataReceipt:
    filename: str
    sha256: str | None
    size: int | None
    link: str | None = None  # real target of a followed in-installation symlink (44.12)

    def as_dict(self) -> dict:
        data = dict(filename=self.filename, sha256=self.sha256, size=self.size)
        if self.link is not None:
            data['link'] = self.link
        return data


@dataclass(frozen=True, slots=True)
class DistributionIdentity:
    name: str
    normalized_name: str
    version: str
    metadata_location: str
    import_root: str
    layout: str
    requires_dist: tuple[str, ...]
    requires_python: str | None
    receipts: tuple[MetadataReceipt, ...]
    metadata_fingerprint: str

    def as_dict(self) -> dict:
        return dict(name=self.name, normalized_name=self.normalized_name, version=self.version,
                    metadata_location=self.metadata_location, import_root=self.import_root,
                    layout=self.layout, requires_dist=list(self.requires_dist),
                    requires_python=self.requires_python,
                    receipts=[r.as_dict() for r in self.receipts],
                    metadata_fingerprint=self.metadata_fingerprint,
                    identity_scope='declared_installation_metadata', source_verified=False)


@dataclass(frozen=True, slots=True)
class EntryPointRegistration:
    group: str
    name: str
    value: str
    object_target: str
    extras: tuple[str, ...]

    def as_dict(self) -> dict:
        return dict(group=self.group, name=self.name, value=self.value,
                    object_target=self.object_target, extras=list(self.extras))


@dataclass(frozen=True, slots=True)
class EntryPointCandidate:
    candidate_id: str
    provider_id: str
    root: str
    path: str
    registration: EntryPointRegistration
    distribution: DistributionIdentity
    disabled: bool = False
    source: str = field(default='entry_point', init=False)
    trust: str = field(default='untrusted', init=False)

    def as_dict(self) -> dict:
        return dict(candidate_id=self.candidate_id, provider_id=self.provider_id,
                    root=self.root, path=self.path, source=self.source, trust=self.trust,
                    disabled=self.disabled, registration=self.registration.as_dict(),
                    distribution=self.distribution.as_dict())


@dataclass(frozen=True, slots=True)
class InstalledProviderRegistrations:
    environment: InterpreterEnvironment
    candidates: tuple[EntryPointCandidate, ...]
    issues: tuple[EntryPointIssue, ...]
    # Metadata symlinks followed inside this interpreter's installation, as
    # (link, real target). Informational: they do not make discovery incomplete.
    links: tuple[tuple[str, str], ...] = ()

    def inspect_provider(self, provider_id: str) -> dict:
        """Presence, not resolution; never select a duplicate or guess another env."""
        if type(provider_id) is not str or PROVIDER.fullmatch(provider_id) is None:
            raise ValueError('expected a native provider identifier')
        matches = [c.as_dict() for c in self.candidates if c.provider_id == provider_id]
        status = 'present' if matches else 'absent' if self.complete else 'incomplete'
        return dict(provider=provider_id, status=status, candidates=matches,
                    reason=(None if matches else 'provider_not_installed_in_active_interpreter'
                            if self.complete else 'installed_discovery_incomplete'),
                    environment=self.environment.as_dict(), complete=self.complete,
                    issues=[i.as_dict() for i in self.issues])

    @property
    def complete(self) -> bool:
        return not self.issues

    def as_dict(self) -> dict:
        data = dict(environment=self.environment.as_dict(), complete=self.complete,
                    candidates=[c.as_dict() for c in self.candidates],
                    issues=[i.as_dict() for i in self.issues])
        if self.links:
            data['links'] = [dict(link=link, target=target) for link, target in self.links]
        return data


class _MetadataError(Exception):
    def __init__(self, code):
        self.code = code


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _json_bytes(data: object) -> bytes:
    return json.dumps(data, sort_keys=True, ensure_ascii=True, separators=(',', ':')).encode('ascii')


def _text(value: object, limit: int = 8192) -> bool:
    return (type(value) is str and 0 < len(value) <= limit
            and not any(ord(c) < 32 or 127 <= ord(c) < 160 or 0xd800 <= ord(c) <= 0xdfff for c in value))


def _diagnostic_path(value: str) -> str:
    # POSIX may decode arbitrary filename bytes with surrogateescape. Invalid
    # Unicode is a diagnostic, not a license to emit non-UTF-8 JSON. ascii() is
    # reversible data; valid Unicode paths retain their exact string.
    return ascii(value) if any(0xd800 <= ord(c) <= 0xdfff for c in value) else value


def _generation(value: os.stat_result) -> tuple:
    return value.st_dev, value.st_ino, value.st_size, value.st_mtime_ns, value.st_ctime_ns


def _installation_roots() -> tuple[str, ...]:
    """Real locations of this interpreter's prefixes and site directories (44.12)."""
    import site
    values = [sys.prefix, sys.base_prefix, sys.exec_prefix, sys.base_exec_prefix]
    try:
        values.extend(site.getsitepackages())
    except AttributeError:  # a few embedded site modules omit it
        pass
    roots = []
    for value in values:
        if type(value) is str and value and '\0' not in value:
            real = os.path.realpath(value)
            if real not in roots:
                roots.append(real)
    return tuple(roots)


def _follow(fd: int, name: str, location: str, roots: tuple[str, ...], links: dict | None) -> bytes:
    """Read a symlinked metadata file whose real target stays inside this interpreter (44.12).

    Homebrew keeps each site-packages dist-info file as a relative link into the
    keg's own site directory. The link is resolved once; the target must be a
    regular file under a real prefix or site directory and is read with the
    ordinary bounded, no-follow reader. The link and its resolution must be
    unchanged afterwards. Links leaving the installation are refused.
    """
    link = os.stat(name, dir_fd=fd, follow_symlinks=False)
    path = os.path.join(location, name)
    target = os.path.realpath(path)
    if not any(target.startswith(root.rstrip(os.sep) + os.sep) for root in roots):
        raise _MetadataError('metadata_link_outside_installation')
    directory, base = os.path.split(target)
    parent = None
    try:
        parent = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
        if _generation(os.fstat(parent)) != _generation(os.stat(directory)):
            raise _MetadataError('metadata_changed')
        raw = _read(parent, base)
    except FileNotFoundError:
        raise _MetadataError('metadata_unavailable') from None
    finally:
        if parent is not None:
            os.close(parent)
    if raw is None:  # a dangling link is unreadable metadata, never an absent file
        raise _MetadataError('metadata_unavailable')
    if (_generation(link) != _generation(os.stat(name, dir_fd=fd, follow_symlinks=False))
            or os.path.realpath(path) != target):
        raise _MetadataError('metadata_changed')
    if links is not None:
        links[name] = target
    return raw


def _read(fd: int, name: str, *, location: str | None = None, roots: tuple[str, ...] = (),
          links: dict | None = None) -> bytes | None:
    """Read a bounded ordinary metadata file relative to a pinned directory.

    With `location` and `roots`, a symlinked file is followed only inside this
    interpreter's installation (see `_follow`); otherwise every symlink is refused.
    """
    child = None
    try:
        try:
            child = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC, dir_fd=fd)
        except OSError as error:
            if error.errno == errno.ELOOP and location is not None and roots:
                return _follow(fd, name, location, roots, links)
            raise
        before = os.fstat(child)
        if not stat.S_ISREG(before.st_mode):
            raise _MetadataError('unsafe_metadata_file')
        if before.st_size > METADATA_MAX_BYTES:
            raise _MetadataError('metadata_too_large')
        chunks = []; remaining = METADATA_MAX_BYTES + 1
        while remaining:
            chunk = os.read(child, min(remaining, 65536))
            if not chunk:
                break
            chunks.append(chunk); remaining -= len(chunk)
        raw = b''.join(chunks)
        if len(raw) > METADATA_MAX_BYTES:
            raise _MetadataError('metadata_too_large')
        if (_generation(before) != _generation(os.fstat(child))
                or _generation(before) != _generation(os.stat(name, dir_fd=fd, follow_symlinks=False))):
            raise _MetadataError('metadata_changed')
        return raw
    except FileNotFoundError:
        if child is not None:
            raise _MetadataError('metadata_changed') from None
        return None
    except OSError:
        raise _MetadataError('metadata_unavailable') from None
    finally:
        if child is not None:
            os.close(child)


def _registrations(raw: bytes | None) -> tuple[metadata.EntryPoint, ...]:
    if raw is None:
        return ()
    try:
        text = raw.decode('utf-8')
        parser = ConfigParser(interpolation=None, delimiters=('=',), strict=True,
                              empty_lines_in_values=False)
        parser.optionxform = str
        parser.read_string(text)
        if not parser.has_section(ENTRY_POINT_GROUP):
            return ()
        if parser.defaults():
            raise _MetadataError('invalid_entry_point_metadata')
        # EntryPoint is metadata only. Do not access .load(), .module or .attr;
        # consumer-specific validation below enforces the SDK's object contract.
        return tuple(metadata.EntryPoint(name=name, value=value, group=ENTRY_POINT_GROUP)
                     for name, value in parser.items(ENTRY_POINT_GROUP, raw=True))
    except (UnicodeError, ConfigError, ValueError):
        raise _MetadataError('invalid_entry_point_metadata') from None


def _registration(ep: metadata.EntryPoint) -> EntryPointRegistration:
    if not _text(ep.name, 64) or PROVIDER.fullmatch(ep.name) is None:
        raise _MetadataError('invalid_provider_registration')
    if not _text(ep.value, 512):
        raise _MetadataError('invalid_object_target')
    match = _TARGET.fullmatch(ep.value)
    if match is None or any(keyword.iskeyword(p) for part in match.group(1, 2) for p in part.split('.')):
        raise _MetadataError('invalid_object_target')
    extras = ()
    if match[3] is not None:
        values = [s.strip() for s in match[3].split(',')]
        if not values or any(_NAME.fullmatch(s) is None for s in values):
            raise _MetadataError('invalid_entry_point_extras')
        extras = tuple(sorted(set(values)))
    return EntryPointRegistration(ep.group, ep.name, ep.value, match[1] + ':' + match[2], extras)


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate key')
        result[key] = value
    return result


def _identity(blobs: dict[str, bytes | None], location: str, root: str, layout: str,
              links: dict | None = None) -> DistributionIdentity:
    raw = blobs['METADATA'] if blobs['METADATA'] is not None else blobs['PKG-INFO']
    if raw is None:
        raise _MetadataError('distribution_identity_missing')
    try:
        headers = HeaderParser(policy=email_policy).parsestr(raw.decode('utf-8'))
        if headers.defects:
            raise ValueError('invalid headers')
        def one(key, required=True):
            values = headers.get_all(key, [])
            if not values and not required:
                return None
            if len(values) != 1 or not _text(str(values[0])):
                raise ValueError('invalid metadata field')
            return str(values[0])
        name, version, format_version = one('Name'), one('Version'), one('Metadata-Version')
        if (_NAME.fullmatch(name) is None or re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._+!\-]{0,127}', version) is None
                or re.fullmatch(r'[0-9]+\.[0-9]+', format_version) is None):
            raise ValueError('invalid identity')
        requires = tuple(str(v) for v in headers.get_all('Requires-Dist', []))
        if any(not _text(v) for v in requires):
            raise ValueError('invalid requirement')
        requires_python = one('Requires-Python', required=False)
        if blobs['direct_url.json'] is not None:
            direct = json.loads(blobs['direct_url.json'].decode('utf-8'), object_pairs_hook=_unique_object)
            if type(direct) is not dict:
                raise ValueError('invalid direct URL metadata')
            info = direct.get('dir_info', {})
            if type(info) is not dict or type(info.get('editable', False)) is not bool:
                raise ValueError('invalid editable metadata')
            if info.get('editable'):
                layout = 'editable'
    except (UnicodeError, ValueError, TypeError, RecursionError):
        raise _MetadataError('invalid_distribution_metadata') from None
    links = links or {}
    receipts = tuple(MetadataReceipt(n, _digest(blobs[n]) if blobs[n] is not None else None,
                                     len(blobs[n]) if blobs[n] is not None else None, links.get(n))
                     for n in _METADATA_FILES)
    fingerprint = _digest(_json_bytes([r.as_dict() for r in receipts]))
    return DistributionIdentity(name, re.sub(r'[-_.]+', '-', name).lower(), version, location,
                                root, layout, requires, requires_python, receipts, fingerprint)


def _candidates(read, location: str, root: str, layout: str,
                links: dict | None = None) -> tuple[list[EntryPointCandidate], list[EntryPointIssue]]:
    raw = read('entry_points.txt')
    eps = _registrations(raw)
    if not eps:
        return [], []
    blobs = {n: raw if n == 'entry_points.txt' else read(n) for n in _METADATA_FILES}
    # Detect ordinary changes in files already captured, not just additions.
    if any(read(n) != raw for n, raw in blobs.items()):
        raise _MetadataError('metadata_changed')
    identity = _identity(blobs, location, root, layout, links)
    candidates = []; issues = []
    for ep in eps:
        try:
            registration = _registration(ep)
        except _MetadataError as error:
            issues.append(EntryPointIssue(error.code, location, ep.name))
            continue
        key = [location, registration.group, registration.name, registration.object_target, registration.extras]
        candidates.append(EntryPointCandidate('entry_point:' + _digest(_json_bytes(key)), ep.name,
                                             root, location, registration, identity))
    return candidates, issues


def _directory(root: Path, roots: tuple[str, ...] = (),
               links: list | None = None) -> tuple[list[EntryPointCandidate], list[EntryPointIssue]]:
    found = []; issues = []; fd = None
    try:
        fd = _open_directory_no_follow(root)
        before = os.fstat(fd)
        with os.scandir(fd) as entries:
            names = []
            for entry in entries:
                if len(names) >= MAX_LOCATION_ENTRIES:
                    raise _MetadataError('too_many_metadata_entries')
                # Only immediate metadata containers; no package/source walk.
                names.append(entry.name)
        for name in sorted(names):
            low = name.lower()
            if not (low.endswith(('.dist-info', '.egg-info')) or (root.suffix == '.egg' and low == 'egg-info')):
                continue
            location = str(root / name); child = None
            if _diagnostic_path(location) != location:
                issues.append(EntryPointIssue('invalid_metadata_location', _diagnostic_path(location)))
                continue
            try:
                child = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=fd)
                opened = os.fstat(child)
                followed = {}
                rows, errors = _candidates(
                    lambda n: _read(child, n, location=location, roots=roots, links=followed), location, str(root),
                    'wheel' if low.endswith('.dist-info') else 'legacy', followed)
                final = os.stat(name, dir_fd=fd, follow_symlinks=False)
                if _generation(opened) != _generation(os.fstat(child)) or _generation(opened) != _generation(final):
                    raise _MetadataError('metadata_changed')
                found.extend(rows); issues.extend(errors)
                if links is not None:
                    links.extend((os.path.join(location, n), target) for n, target in sorted(followed.items()))
            except OSError:
                issues.append(EntryPointIssue('metadata_directory_unavailable', location))
            except _MetadataError as error:
                issues.append(EntryPointIssue(error.code, location))
            finally:
                if child is not None:
                    os.close(child)
        final_fd = _open_directory_no_follow(root)
        try:
            if _generation(before) != _generation(os.fstat(fd)) or _generation(before) != _generation(os.fstat(final_fd)):
                raise _MetadataError('metadata_root_changed')
        finally:
            os.close(final_fd)
    except _MetadataError as error:
        return [], [EntryPointIssue(error.code, str(root))]
    except OSError:
        return [], [EntryPointIssue('metadata_root_unavailable', str(root))]
    finally:
        if fd is not None:
            os.close(fd)
    return found, issues


def _archive(root: Path) -> tuple[list[EntryPointCandidate], list[EntryPointIssue]]:
    """ZIP/egg sys.path entries: only named metadata members, never Python files."""
    found = []; issues = []
    try:
        fd = os.open(root, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
        with os.fdopen(fd, 'rb') as stream:
            before = os.fstat(stream.fileno())
            if not stat.S_ISREG(before.st_mode):
                raise _MetadataError('unsafe_metadata_archive')
            with zipfile.ZipFile(stream) as archive:
                members = archive.infolist()
                if len(members) > MAX_LOCATION_ENTRIES:
                    raise _MetadataError('too_many_metadata_entries')
                grouped = {}
                for item in members:
                    parts = item.filename.split('/')
                    if len(parts) != 2 or parts[1] not in _METADATA_FILES:
                        continue
                    low = parts[0].lower()
                    if low.endswith(('.dist-info', '.egg-info')) or (root.suffix == '.egg' and low == 'egg-info'):
                        grouped.setdefault(parts[0], {}).setdefault(parts[1], []).append(item)
                for directory, entries in sorted(grouped.items()):
                    location = str(root) + '!/' + directory
                    def read(name):
                        if name not in entries:
                            return None
                        selected = entries[name]
                        if len(selected) != 1:
                            raise _MetadataError('duplicate_archive_metadata')
                        info = selected[0]; mode = info.external_attr >> 16
                        if (info.flag_bits & 1 or stat.S_IFMT(mode) not in (0, stat.S_IFREG)):
                            raise _MetadataError('unsafe_metadata_file')
                        if info.file_size > METADATA_MAX_BYTES:
                            raise _MetadataError('metadata_too_large')
                        with archive.open(info) as item:
                            raw = item.read(METADATA_MAX_BYTES + 1)
                        if len(raw) > METADATA_MAX_BYTES:
                            raise _MetadataError('metadata_too_large')
                        return raw
                    try:
                        rows, errors = _candidates(read, location, str(root), 'zip')
                        found.extend(rows); issues.extend(errors)
                    except _MetadataError as error:
                        issues.append(EntryPointIssue(error.code, location))
            if (_generation(before) != _generation(os.fstat(stream.fileno()))
                    or _generation(before) != _generation(root.stat(follow_symlinks=False))):
                raise _MetadataError('metadata_root_changed')
    except _MetadataError as error:
        return [], [EntryPointIssue(error.code, str(root))]
    except (OSError, UnicodeError, zipfile.BadZipFile, NotImplementedError, RuntimeError):
        return [], [EntryPointIssue('metadata_archive_unavailable', str(root))]
    return found, issues


def capture_entry_points() -> InstalledProviderRegistrations:
    """Capture only this interpreter's installed registrations and environment.

    There is intentionally no alternative interpreter, path, install or load
    argument. Resolve sys.path entries once against CWD; deduplicate aliases but
    retain conflicting registrations across distinct distributions. A missing
    provider means absent *here*, not a claim about another Python installation.
    """
    paths = []; issues = []
    for value in tuple(sys.path):
        if type(value) is not str:
            issues.append(EntryPointIssue('unsupported_search_path', '<non-string>'))
            continue
        try:
            if '\0' in value or any(0xd800 <= ord(c) <= 0xdfff for c in value):
                raise ValueError('invalid search path')
            path = str(Path(value or '.').resolve(strict=False))
            # An ordinary alias/CWD may resolve through a POSIX surrogateescape
            # path even when the original sys.path string is valid Unicode.
            if _diagnostic_path(path) != path:
                issues.append(EntryPointIssue('invalid_search_path', _diagnostic_path(path)))
                continue
        except (OSError, RuntimeError, ValueError):
            issues.append(EntryPointIssue('invalid_search_path', _diagnostic_path(value)))
            continue
        if path not in paths:
            paths.append(path)
    for field_name, value in (('executable', sys.executable), ('prefix', sys.prefix), ('base_prefix', sys.base_prefix)):
        if _diagnostic_path(value) != value:
            issues.append(EntryPointIssue('invalid_interpreter_path', field_name))
    env = InterpreterEnvironment(_diagnostic_path(sys.executable), _diagnostic_path(sys.prefix), _diagnostic_path(sys.base_prefix),
                                 platform.python_version(), sys.implementation.name, tuple(paths))
    candidates = []; links = []
    roots = _installation_roots()
    for value in paths:
        path = Path(value)
        try:
            info = path.stat(follow_symlinks=False)
        except FileNotFoundError:
            # Python routinely lists a nonexistent standard-library ZIP.
            continue
        except OSError:
            issues.append(EntryPointIssue('metadata_root_unavailable', value)); continue
        if stat.S_ISDIR(info.st_mode):
            rows, errors = _directory(path, roots, links)
        elif stat.S_ISREG(info.st_mode):
            rows, errors = _archive(path)
        else:
            rows, errors = [], [EntryPointIssue('unsafe_metadata_root', value)]
        candidates.extend(rows); issues.extend(errors)
    return InstalledProviderRegistrations(env,
        tuple(sorted(candidates, key=lambda c: (c.provider_id, c.path, c.registration.value, c.candidate_id))),
        tuple(sorted(issues, key=lambda i: (i.location, i.code, i.registration or ''))),
        tuple(sorted(set(links))))


__all__ = ['ENTRY_POINT_GROUP', 'EntryPointIssue', 'InterpreterEnvironment', 'MetadataReceipt',
           'DistributionIdentity', 'EntryPointRegistration', 'EntryPointCandidate',
           'InstalledProviderRegistrations', 'capture_entry_points']
