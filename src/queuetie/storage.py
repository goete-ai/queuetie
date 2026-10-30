"""POSIX cooperative writer locking and per-file durable atomic publication."""
from __future__ import annotations
from contextlib import contextmanager
import fcntl
import json
import math
import os
from pathlib import Path
import re
import stat
import tempfile
from .errors import TaskError, require

_SURROGATE_ESCAPE = re.compile(r'\\u[dD][89a-fA-F]')


def read_json(path: Path):
    return decode_json(path.read_bytes(), str(path))


def decode_json(raw: bytes | str, name: str):
    """One strict UTF-8/JSON boundary for files and embedded metadata.

    Do not change process-wide parser limits. Numeric conversion/depth failures
    are expected invalid input, not uncaught programming errors. Validate finite
    floats as they are decoded. Valid UTF-8 input can acquire lone surrogates only
    through Unicode escapes; those inputs also need iterative string validation.
    """
    def unique(pairs):
        # The common case needs no Python loop or per-key error formatting.
        # On a duplicate, retain the first repeated key's existing diagnostic.
        result = dict(pairs)
        if len(result) == len(pairs):
            return result
        result = {}
        for key, value in pairs:
            if key in result:
                raise TaskError(f'{name}: duplicate JSON key {key!r}')
            result[key] = value
        return result

    def invalid_constant(value):
        raise TaskError(f'{name}: non-finite JSON number {value} is not permitted')

    def finite_float(text):
        value = float(text)
        require(math.isfinite(value), f'{name}: non-finite JSON number is not permitted')
        return value

    require(isinstance(raw, (bytes, str)), f'{name}: expected UTF-8 JSON bytes or text')
    try:
        text = raw.decode('utf-8') if isinstance(raw, bytes) else raw
        if isinstance(raw, str):
            text.encode('utf-8')
        value = json.loads(text, object_pairs_hook=unique, parse_constant=invalid_constant,
                           parse_float=finite_float)
        if not _SURROGATE_ESCAPE.search(text):
            return value
        pending = [value]
        while pending:
            item = pending.pop()
            if isinstance(item, str):
                item.encode('utf-8')
            elif isinstance(item, dict):
                pending.extend(item.keys())
                pending.extend(item.values())
            elif isinstance(item, list):
                pending.extend(item)
        return value
    except TaskError:
        raise
    except (ValueError, RecursionError) as error:
        # UnicodeError and JSONDecodeError are ValueErrors too. Their diagnostics
        # escape offending characters, keeping even --json error output valid.
        raise TaskError(f'{name}: invalid JSON input: {error}') from error


def atomic_write(path: Path, text: str) -> None:
    """Replace one file, preserve its mode, and never translate UTF-8/CRLF bytes."""
    path.parent.mkdir(parents=True, exist_ok=True)
    require(not path.is_symlink(), f'refusing to replace symlink: {path}')
    mode = stat.S_IMODE(path.stat().st_mode) if path.exists() else 0o644
    fd, name = tempfile.mkstemp(prefix='.' + path.name + '-', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as stream:
            os.fchmod(stream.fileno(), mode)
            stream.write(text.encode('utf-8'))
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name, path)
        directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def atomic_remove(path: Path) -> None:
    """Remove one generated file durably; never follow a symlink."""
    require(not path.is_symlink(), f'refusing to remove symlink: {path}')
    os.unlink(path)
    directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)


def optional_regular_bytes(path: Path, *, max_bytes: int | None = None) -> bytes | None:
    """Read optional configuration without blocking; optionally cap bytes before parsing."""
    if max_bytes is not None and (type(max_bytes) is not int or max_bytes < 1):
        raise ValueError('max_bytes must be a positive integer')
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except FileNotFoundError:
        return None
    try:
        require(stat.S_ISREG(os.fstat(fd).st_mode),
                f'expected a regular configuration file: {path}')
        with os.fdopen(fd, 'rb', closefd=False) as stream:
            raw = stream.read() if max_bytes is None else stream.read(max_bytes + 1)
        require(max_bytes is None or len(raw) <= max_bytes, 'configuration exceeds the byte limit')
        return raw
    finally:
        os.close(fd)


def optional_bytes(path: Path) -> bytes | None:
    return path.read_bytes() if os.path.lexists(path) else None


def open_lock(path: Path, *, create: bool) -> int | None:
    """Admit a regular, non-symlink lock descriptor without blocking on a FIFO.

    Both reader and writer locking use this boundary. O_NONBLOCK affects opening
    special files, not flock: cooperating regular-file locks still wait normally.
    The descriptor check also covers replacement between path inspection and open.
    """
    require(not path.is_symlink(), f'refusing symlink lock: {path}')
    flags = os.O_NOFOLLOW | os.O_NONBLOCK
    flags |= os.O_CREAT | os.O_RDWR if create else os.O_RDONLY
    try:
        fd = os.open(path, flags, 0o600)
    except FileNotFoundError:
        if not create:
            return None
        raise
    try:
        require(stat.S_ISREG(os.fstat(fd).st_mode), f'lock must be a regular file: {path}')
        return fd
    except BaseException:
        os.close(fd)
        raise


@contextmanager
def state_lock(root: Path):
    """Never unlink the lock file: waiters must continue to use the same inode."""
    path = Path(root) / '.task-state.lock'
    fd = open_lock(path, create=True)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        held = os.fstat(fd)
        try:
            current = path.stat(follow_symlinks=False)
        except FileNotFoundError as error:
            raise TaskError('writer lock disappeared while waiting; retry the operation', code='conflict') from error
        require((held.st_dev, held.st_ino) == (current.st_dev, current.st_ino),
                'writer lock changed while waiting; retry the operation', code='conflict')
        from .api_revision import check_locked
        check_locked(root)
        yield
    finally:
        os.close(fd)


def snapshot(paths) -> dict[Path, bytes | None]:
    return {path: optional_bytes(path) for path in paths}


def publish(outputs, expected, *, writer=atomic_write, validate_paths=None, remove=None):
    """CAS-check cooperating generation inputs before each independent replace.

    Editors ignoring the lock can still race the final check/replace. A sequence
    is not an all-files filesystem transaction. Retrying the same operation (or
    sync for a stale derived view) repairs an interrupted publication.
    """
    expected = dict(expected)
    remove = remove or atomic_remove
    for path, text in outputs:
        if validate_paths:
            validate_paths()
        require(all(optional_bytes(p) == old for p, old in expected.items()),
                'tracker files changed during publication; inspect the changes and retry', code='conflict')
        if path not in expected:
            # A content-derived output (42.01) outside the captured snapshot is
            # created only where nothing exists; an existing file is never replaced.
            require(optional_bytes(path) is None,
                    f'{path.name}: refusing to replace a file outside the captured generation',
                    code='conflict')
            expected[path] = None
        if text is None:
            # Retire an orphaned generated output (its content was CAS-checked above).
            if expected[path] is not None:
                remove(path)
                expected[path] = None
            continue
        raw = text.encode('utf-8')
        if expected.get(path) != raw:
            writer(path, text)
            expected[path] = raw
