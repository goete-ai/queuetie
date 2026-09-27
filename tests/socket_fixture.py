"""Real filesystem socket fixtures, including containers that deny AF_UNIX."""
from __future__ import annotations

import errno
import os
from pathlib import Path
import socket
import stat


def create_socket_file(path):
    """Create a socket inode without requiring a listening or connected socket.

    Prefer the portable bind operation. Some execution containers deny AF_UNIX
    creation with EPERM while allowing filesystem socket nodes. Their fallback
    still presents an actual S_IFSOCK inode to provider discovery; no candidate
    checks are skipped or mocked. Other failures remain test failures.
    """
    path = Path(path).absolute()
    try:
        with socket.socket(socket.AF_UNIX) as sock:
            previous = Path.cwd()
            try:
                # Keep long temporary directories outside the AF_UNIX address.
                os.chdir(path.parent)
                sock.bind(path.name)
            finally:
                os.chdir(previous)
    except PermissionError as error:
        if error.errno != errno.EPERM:
            raise
        os.mknod(path, stat.S_IFSOCK | 0o600)
    if not stat.S_ISSOCK(path.lstat().st_mode):
        raise AssertionError('provider-discovery fixture must be a real socket inode')
    return path
