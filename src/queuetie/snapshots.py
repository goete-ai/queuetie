"""Coherent read-only project snapshots without creating or modifying lock files."""
from __future__ import annotations
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date
from . import clock
import fcntl
import os
from pathlib import Path
from .config import Config, validate_policy
from .errors import TaskError, require
from .history import git_head
from .storage import decode_json, snapshot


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
    require(not path.is_symlink(), f'refusing symlink lock: {path}')
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    except FileNotFoundError:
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
                result = ProjectSnapshot(config, files, (policy, policy_raw), head, clock.today_utc())
            return result
        except _ChangedDuringRead:
            continue
    raise TaskError('project files or writer lock changed repeatedly while reading; retry the inspection', code='conflict')
