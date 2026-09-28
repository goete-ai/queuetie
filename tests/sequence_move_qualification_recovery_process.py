"""Real CLI dispatch with test-only durable-write and lock barriers for 25.06.

Barrier traffic uses inherited descriptors, leaving both product output streams
untouched. Killing this process after a reported replacement bypasses exception
handlers and exercises the on-disk recovery protocol itself.
"""
from contextlib import contextmanager
import json
import os
import sys
from unittest import mock


def main(argv):
    mode, ready, release, *command = argv
    ready, release = int(ready), int(release)
    from queuetie.cli import main as cli
    from queuetie.storage import atomic_write, state_lock
    from sequence_transfer_support import forbid_providers

    def barrier(record):
        os.write(ready, json.dumps(record).encode('utf-8') + b'\n')
        if os.read(release, 1) != b'R':
            raise AssertionError('qualification process barrier was not released')

    writes = 0

    def replace(path, text):
        nonlocal writes
        atomic_write(path, text)
        writes += 1
        stage = int(mode.split(':', 1)[1])
        if writes == stage:
            if mode.startswith('raise:'):
                raise OSError('qualification interruption after durable recovery replacement')
            barrier(dict(phase='published', stage=stage, filename=path.name))

    @contextmanager
    def lock(root):
        barrier(dict(phase='before_lock'))
        with state_lock(root) as held:
            yield held

    if mode == 'lock':
        # Move and sync use distinct imported aliases of the same native lock.
        with mock.patch('queuetie.sequence_transfer_operations.state_lock', side_effect=lock), \
             mock.patch('queuetie.operations.state_lock', side_effect=lock), forbid_providers():
            return cli(command)
    with mock.patch('queuetie.operations.atomic_write', side_effect=replace), forbid_providers():
        return cli(command)


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
