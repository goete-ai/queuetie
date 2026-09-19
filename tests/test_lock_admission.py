"""Special files cannot turn an inspection into a blocking open or split a writer lock."""
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys
from unittest import mock

from queuetie.errors import TaskError
from queuetie.snapshots import capture_project
from queuetie.storage import open_lock, state_lock
from test_product import ProductCase, ROOT


class LockAdmissionTests(ProductCase):
    def test_fifo_cli_reader_and_writer_fail_without_changing_managed_files(self):
        self.setup_tasks()
        path = self.root / '.task-state.lock'
        path.unlink()
        os.mkfifo(path)
        before = self.files()
        for command in [('status',), ('edit', '01.01', '--priority', '2')]:
            with self.subTest(command=command):
                result = subprocess.run([sys.executable, '-m', 'queuetie', *command, '--json'],
                    cwd=self.root, env=dict(os.environ, PYTHONPATH=str(ROOT / 'src')),
                    text=True, capture_output=True, timeout=5)
                self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                self.assertIn('regular file', json.loads(result.stderr)['error']['message'])
                self.assertNotIn('Traceback', result.stderr)
                self.assertEqual(before, self.files())

    def test_directory_lock_is_rejected_before_read_or_mutation(self):
        path = self.root / '.task-state.lock'
        path.mkdir()
        for create in (True, False):
            with self.subTest(create=create):
                with self.assertRaises((TaskError, OSError)):
                    open_lock(path, create=create)

    def test_absent_reader_does_not_create_lock(self):
        path = self.root / '.task-state.lock'
        self.assertIsNone(open_lock(path, create=False))
        self.assertFalse(path.exists())

    def test_symlink_locks_do_not_touch_the_target(self):
        target = self.root / 'target'
        target.write_text('keep')
        path = self.root / '.task-state.lock'
        path.symlink_to(target)
        for create in (True, False):
            with self.subTest(create=create), self.assertRaisesRegex(TaskError, 'symlink'):
                open_lock(path, create=create)
        self.assertEqual(target.read_text(), 'keep')

    def test_special_file_descriptor_is_closed_on_rejection(self):
        path = self.root / '.task-state.lock'
        os.mkfifo(path)
        close = os.close
        with mock.patch('queuetie.storage.os.close', wraps=close) as closed:
            with self.assertRaisesRegex(TaskError, 'regular file'):
                open_lock(path, create=False)
            fd = closed.call_args.args[0]
        with self.assertRaises(OSError):
            os.fstat(fd)

    def test_writer_rejects_exchanged_or_removed_lock_after_waiting(self):
        path = self.root / '.task-state.lock'
        for replace in (False, True):
            path.touch()
            def swap(fd, operation):
                path.unlink()
                if replace:
                    path.touch()
            with self.subTest(replace=replace), mock.patch('queuetie.storage.fcntl.flock', side_effect=swap):
                with self.assertRaisesRegex(TaskError, 'writer lock (changed|disappeared)') as caught:
                    with state_lock(self.root):
                        self.fail('stale writer was admitted')
                self.assertEqual(caught.exception.code, 'conflict')

    def test_regular_lock_inode_and_mode_are_retained_and_closed_on_exception(self):
        path = self.root / '.task-state.lock'
        close = os.close
        with mock.patch('queuetie.storage.os.close', wraps=close) as closed:
            with self.assertRaisesRegex(RuntimeError, 'test-body'):
                with state_lock(self.root):
                    identity = path.stat().st_ino
                    raise RuntimeError('test-body')
            self.assertEqual(closed.call_count, 1)
        with state_lock(self.root):
            self.assertEqual(path.stat().st_ino, identity)
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        self.assertTrue(path.exists())
