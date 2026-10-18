"""POSIX no-follow, bounded file operations for provider artifact/trust capture.

These helpers protect path traversal and observable replacement races. They are
not a defence against arbitrary Python already executing as the same user.
"""
from __future__ import annotations

from contextlib import contextmanager
import os
from pathlib import Path, PurePosixPath
import stat


class ProviderTrustError(ValueError):
    """Fail-closed host policy/data error with a stable code and fixed message."""

    def __init__(self, code: str):
        self.code = code
        super().__init__('provider authorization failed: ' + code)


HOST_ALIAS_LIMIT = 16


def resolve_host_aliases(path: str | Path) -> Path:
    """Replace host-managed ancestor aliases in an absolute path by their targets.

    Only a root-owned symlink inside a root-owned directory that is not group or
    other writable is followed, such as macOS /var, /tmp and /etc. Nobody but
    root can create or retarget such a link. Every other link, and anything after
    a missing component, is returned unchanged so no-follow walks still refuse
    it. This is a lexical canonical spelling, not an authorization decision.
    """
    path = Path(path)
    parts, current, index, followed = path.parts, Path(path.anchor), 1, 0
    while index < len(parts):
        candidate = current / parts[index]
        try:
            info = os.lstat(candidate)
            if not stat.S_ISLNK(info.st_mode):
                current, index = candidate, index + 1
                continue
            parent = os.lstat(current)
            if (info.st_uid != 0 or parent.st_uid != 0 or parent.st_mode & 0o022
                    or followed >= HOST_ALIAS_LIMIT):
                break
            target = Path(os.path.normpath(current / os.readlink(candidate)))
        except OSError:
            break
        followed += 1
        parts, current, index = target.parts + parts[index + 1:], Path(target.anchor), 1
    return Path(current, *parts[index:])


def absolute_path(value: str | Path) -> str:
    if not isinstance(value, (str, Path)):
        raise ProviderTrustError('invalid_path')
    text = str(value)
    if (not text or '\0' in text or any(0xd800 <= ord(c) <= 0xdfff for c in text)
            or not Path(text).is_absolute() or '..' in Path(text).parts):
        raise ProviderTrustError('invalid_path')
    return str(Path(text))


def relative_path(value: str) -> str:
    if (type(value) is not str or not value or len(value) > 1024
            or '\\' in value or ':' in value or any(ord(c) < 32 or 0xd800 <= ord(c) <= 0xdfff for c in value)
            or PurePosixPath(value).is_absolute() or any(p in ('', '.', '..') for p in value.split('/'))):
        raise ProviderTrustError('invalid_relative_path')
    return value


def generation(info: os.stat_result) -> tuple:
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns,
            info.st_mode, info.st_uid, info.st_nlink)


def directory_identity(info: os.stat_result) -> tuple[int, int]:
    return info.st_dev, info.st_ino


@contextmanager
def open_directory(path: str | Path, *, create: bool = False):
    """Never follow any component. Newly created components are private."""
    path = absolute_path(path)
    fd = None
    try:
        fd = os.open('/', os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
        for part in Path(path).parts[1:]:
            if create:
                try:
                    os.mkdir(part, 0o700, dir_fd=fd)
                except FileExistsError:
                    pass
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=fd)
            os.close(fd); fd = child
        yield fd
    except OSError as error:
        code = 'path_missing' if isinstance(error, FileNotFoundError) else 'unsafe_or_unavailable_path'
        raise ProviderTrustError(code) from error
    finally:
        if fd is not None:
            os.close(fd)


def verify_directory(fd: int, path: str | Path) -> None:
    with open_directory(path) as current:
        if directory_identity(os.fstat(fd)) != directory_identity(os.fstat(current)):
            raise ProviderTrustError('directory_changed')


def private(info: os.stat_result, *, directory: bool = False) -> None:
    expected = 0o700 if directory else 0o600
    if (info.st_uid != os.geteuid() or stat.S_IMODE(info.st_mode) != expected
            or (not directory and (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1))):
        raise ProviderTrustError('unsafe_state_permissions')


def read_relative(root_fd: int, name: str, *, maximum: int, optional: bool = False,
                  private_file: bool = False) -> tuple[bytes, int] | None:
    """Read exactly one ordinary file, with no-follow parents and race checks."""
    parts = relative_path(name).split('/')
    fd = os.dup(root_fd); source = None
    try:
        for part in parts[:-1]:
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=fd)
            os.close(fd); fd = child
        source = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC, dir_fd=fd)
        before = os.fstat(source)
        if not stat.S_ISREG(before.st_mode):
            raise ProviderTrustError('unsafe_artifact_file')
        if private_file:
            private(before)
        if before.st_size > maximum:
            raise ProviderTrustError('artifact_too_large')
        chunks = []; remaining = maximum + 1
        while remaining:
            block = os.read(source, min(65536, remaining))
            if not block:
                break
            chunks.append(block); remaining -= len(block)
        content = b''.join(chunks)
        if len(content) > maximum:
            raise ProviderTrustError('artifact_too_large')
        if (generation(before) != generation(os.fstat(source))
                or generation(before) != generation(os.stat(parts[-1], dir_fd=fd, follow_symlinks=False))):
            raise ProviderTrustError('artifact_changed')
        return content, stat.S_IMODE(before.st_mode)
    except FileNotFoundError as error:
        if optional and source is None:
            return None
        raise ProviderTrustError('artifact_missing') from error
    except OSError as error:
        raise ProviderTrustError('unsafe_or_unavailable_artifact') from error
    finally:
        if source is not None:
            os.close(source)
        os.close(fd)
