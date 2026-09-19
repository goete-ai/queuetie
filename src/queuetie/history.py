"""Read-only optional Git history, used solely to age commit-based deferrals."""
from __future__ import annotations
import os
import re
import subprocess
from .errors import TaskError, require


def _run(root, *args):
    # A caller's alternate index/worktree must not redirect this project's history.
    env = {k: v for k, v in os.environ.items() if k not in {
        'GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE', 'GIT_COMMON_DIR',
        'GIT_OBJECT_DIRECTORY', 'GIT_ALTERNATE_OBJECT_DIRECTORIES'}}
    return subprocess.run(['git', '-C', str(root), *args], text=True,
                          encoding='utf-8', errors='replace', capture_output=True,
                          env=env, timeout=30)


def git(root, *args):
    try:
        result = _run(root, *args)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise TaskError(f'Git history unavailable: {error}') from error
    require(result.returncode == 0, f'Git history unavailable: {result.stderr.strip()}')
    return result.stdout.strip()


def git_head(root):
    try:
        result = _run(root, 'rev-parse', '--verify', 'HEAD')
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return None
    return result.stdout.strip() if result.returncode == 0 else None


def commit_id(value):
    return isinstance(value, str) and re.fullmatch(r'(?:[0-9a-f]{40}|[0-9a-f]{64})', value)
