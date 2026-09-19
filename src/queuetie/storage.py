"""POSIX cooperative writer locking and per-file durable atomic publication."""
from __future__ import annotations
from contextlib import contextmanager
import fcntl
import json
import os
from pathlib import Path
import stat
import tempfile
from .errors import TaskError, require


def read_json(path: Path):
    return decode_json(path.read_bytes(), str(path))


def decode_json(raw: bytes, name: str):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, f'{name}: duplicate JSON key {key}')
            result[key] = value
        return result
    try:
        return json.loads(raw.decode('utf-8'), object_pairs_hook=unique)
    except (UnicodeError, json.JSONDecodeError) as error:
        raise TaskError(f'{name}: {error}') from error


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


def optional_bytes(path: Path) -> bytes | None:
    return path.read_bytes() if os.path.lexists(path) else None


@contextmanager
def state_lock(root: Path):
    """Never unlink the lock file: waiters must continue to use the same inode."""
    root = Path(root)
    path = root / '.task-state.lock'
    require(not path.is_symlink(), f'refusing symlink lock: {path}')
    fd = os.open(path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'a') as stream:
        fcntl.flock(stream.fileno(), fcntl.LOCK_EX)
        yield


def snapshot(paths) -> dict[Path, bytes | None]:
    return {path: optional_bytes(path) for path in paths}


def publish(outputs, expected, *, writer=atomic_write, validate_paths=None):
    """CAS-check cooperating generation inputs before each independent replace.

    Editors ignoring the lock can still race the final check/replace. A sequence
    is not an all-files filesystem transaction. Retrying the same operation (or
    sync for a stale derived view) repairs an interrupted publication.
    """
    expected = dict(expected)
    for path, text in outputs:
        if validate_paths:
            validate_paths()
        require(all(optional_bytes(p) == old for p, old in expected.items()),
                'tracker files changed during publication; inspect the changes and retry', code='conflict')
        raw = text.encode('utf-8')
        if expected.get(path) != raw:
            writer(path, text)
            expected[path] = raw
