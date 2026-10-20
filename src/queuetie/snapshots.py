"""Coherent read-only project snapshots without creating or modifying lock files."""
from __future__ import annotations
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date, datetime
from . import clock
import fcntl
import os
from pathlib import Path
from .config import Config, validate_policy
from .errors import TaskError, require
from .history import git_head
from .storage import decode_json, snapshot, open_lock


class _ChangedDuringRead(TaskError):
    pass


@contextmanager
def _read_lock(root: Path):
    """Share an existing writer inode; absence is checked again before returning.

    A first writer creates the persistent inode before replacing any inputs. If
    one appears while a lockless reader captures data, that reader retries under
    the new lock. A writer starting only after the final check leaves the already
    captured, earlier generation valid. No read-to-write upgrade is used.
    """
    path = root / '.task-state.lock'
    fd = open_lock(path, create=False)
    if fd is None:
        try:
            yield
        finally:
            if os.path.lexists(path):
                raise _ChangedDuringRead('a writer lock appeared while reading')
        return
    try:
        fcntl.flock(fd, fcntl.LOCK_SH)
        identity = os.fstat(fd)
        yield
        try:
            current = path.stat(follow_symlinks=False)
        except FileNotFoundError as error:
            raise _ChangedDuringRead('writer lock disappeared while reading') from error
        if (identity.st_dev, identity.st_ino) != (current.st_dev, current.st_ino):
            raise _ChangedDuringRead('writer lock changed while reading')
    finally:
        os.close(fd)


@dataclass(frozen=True)
class ProjectSnapshot:
    config: Config
    files: dict[Path, bytes | None]
    policy: tuple[dict, bytes | None]
    head: str | None
    today: date
    now: datetime


def capture_project(root: Path) -> ProjectSnapshot:
    root = Path(root).resolve()
    for _ in range(3):
        try:
            with _read_lock(root):
                config = Config.load(root)
                files = snapshot(config.managed_paths())
                head = git_head(root)
                # Detect observable edits made by a noncooperating editor. An
                # editor can still race the final verification (documented).
                if files[config.config_file] != config.raw or files != snapshot(config.managed_paths()):
                    raise _ChangedDuringRead('project files changed while reading')
                config.validate_paths()
                policy_raw = files[config.policy]
                policy = (validate_policy(decode_json(policy_raw, str(config.policy))) if policy_raw is not None
                          else {'schema': 1, 'optional_groups': []})
                result = ProjectSnapshot(config, files, (policy, policy_raw), head, clock.today_utc(), clock.now_utc())
            return result
        except _ChangedDuringRead:
            continue
    raise TaskError('project files or writer lock changed repeatedly while reading; retry the inspection', code='conflict')


def capture_catalogue(root: Path, path: Path) -> bytes:
    """Capture a configured comparison input, not the incoming project's state.

    A catalogue comparison validates definitions using the caller's policy. It
    must not parse or even read the other project's history or recovery receipts.
    Bind configuration and exact catalogue bytes under the ordinary reader lock;
    a changed binding fails instead of silently selecting a different file.
    """
    root, path = Path(root).resolve(), Path(path).resolve()
    for _ in range(3):
        try:
            with _read_lock(root):
                config = Config.load(root)
                require(config.tasks == path, 'incoming catalogue binding changed; retry comparison with the intended path', code='conflict')
                paths = [config.config_file, path]
                files = snapshot(paths)
                if files[config.config_file] != config.raw or files != snapshot(paths):
                    raise _ChangedDuringRead('incoming catalogue or configuration changed while reading')
                config.validate_paths()
                require(files[path] is not None, f'{path}: incoming catalogue is missing', code='io_error')
                raw = files[path]
            return raw
        except _ChangedDuringRead:
            continue
    raise TaskError('incoming catalogue or writer lock changed repeatedly while reading; retry comparison', code='conflict')
