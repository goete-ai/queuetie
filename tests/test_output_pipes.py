"""Actual early-closing pipes must not fail at Python's buffered shutdown flush."""
from contextlib import redirect_stderr, redirect_stdout
import io
import json
import os
import subprocess
import sys
from unittest import mock

from queuetie.cli import main
from queuetie.operations import edit_task
from queuetie.tracker import Tracker
from test_product import ProductCase, ROOT


class OutputPipeTests(ProductCase):
    def closed_pipe(self, *args, channel='stdout'):
        read, write = os.pipe()
        os.close(read)
        env = dict(os.environ, PYTHONPATH=str(ROOT / 'src'))
        env.pop('PYTHONUNBUFFERED', None)
        try:
            process = subprocess.Popen(
                [sys.executable, '-m', 'queuetie', '--root', str(self.root), *args],
                cwd=self.root, env=env, text=True,
                stdout=write if channel == 'stdout' else subprocess.PIPE,
                stderr=write if channel == 'stderr' else subprocess.PIPE)
        finally:
            os.close(write)
        try:
            out, err = process.communicate(timeout=15)
        finally:
            if process.poll() is None:
                process.kill()
                process.communicate(timeout=5)
        self.assertEqual(process.returncode, 0, (out, err))
        self.assertFalse(out or err, (out, err))

    def test_small_buffered_status_flushes_inside_error_boundary(self):
        self.setup_tasks()
        before = self.files()
        self.closed_pipe('status', '--json')
        self.assertEqual(before, self.files())

    def test_large_json_write_also_stops_quietly(self):
        self.setup_tasks()
        edit_task(self.root, '01.01', changes={'description': 'large output ' * 40000})
        before = self.files()
        self.closed_pipe('status', '01.01', '--json')
        self.assertEqual(before, self.files())

    def test_help_and_version_do_not_fail_during_argparse_shutdown(self):
        for args in (('--help',), ('--version',), ('status', '--help')):
            with self.subTest(args=args):
                self.closed_pipe(*args)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_closed_error_pipe_is_handled_for_workflow_and_argument_errors(self):
        self.setup_tasks()
        before = self.files()
        for args in (('status', '99.99', '--json'), ('unrecognized-verb', '--json')):
            with self.subTest(args=args):
                self.closed_pipe(*args, channel='stderr')
        self.assertEqual(before, self.files())

    def test_published_completion_is_not_replayed_or_rolled_back_for_output_failure(self):
        self.setup_tasks()
        self.closed_pipe('done', '01.01', '--message', 'Recorded once despite closed consumer', '--json')
        tracker = Tracker(self.root)
        self.assertTrue(tracker.tasks['01.01'].done)
        self.assertEqual((self.root / 'DONE.md').read_text().count('Recorded once despite closed consumer'), 1)
        self.cli('check', '--generated', '--strict-evidence')

    def test_consumer_can_close_after_reading_one_line(self):
        self.setup_tasks()
        edit_task(self.root, '01.01', changes={'description': 'bounded pipe output ' * 40000})
        process = subprocess.Popen(
            [sys.executable, '-m', 'queuetie', '--root', str(self.root), 'status', '01.01', '--json'],
            env=dict(os.environ, PYTHONPATH=str(ROOT / 'src')), text=True,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            self.assertEqual(process.stdout.readline(), '{\n')
            process.stdout.close()
            process.stdout = None
            out, err = process.communicate(timeout=15)
            self.assertEqual(process.returncode, 0, err)
            self.assertEqual(err, '')
        finally:
            if process.poll() is None:
                process.kill()
                process.communicate(timeout=5)

    def test_in_process_redirected_output_and_error_codes_are_preserved(self):
        self.setup_tasks()
        with redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err:
            self.assertEqual(main(['--root', str(self.root), 'status', '--json']), 0)
            self.assertIs(sys.stdout, out)
            self.assertTrue(json.loads(out.getvalue())['ok'])
            out.seek(0); out.truncate(0)
            self.assertEqual(main(['--root', str(self.root), 'status', '99.99', '--json']), 2)
            self.assertEqual(out.getvalue(), '')
            self.assertEqual(json.loads(err.getvalue())['error']['code'], 'unknown_identity')
