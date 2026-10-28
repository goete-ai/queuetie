"""An idle `watch` stops when its output consumer goes away (01.15)."""
import json
import os
from pathlib import Path
import pty
import socket
import subprocess
import sys
import tempfile
import time
import unittest

from queuetie.api import Project
from queuetie.change_cli import consumer_gone_check

SOURCE = Path(__file__).resolve().parents[1]
ENV = dict(os.environ, PYTHONPATH=str(SOURCE / 'src'), PYTHONDONTWRITEBYTECODE='1')
LIMIT = 2.0  # seconds from consumer loss to a stopped watcher


def files(root):
    return {str(p.relative_to(root)): p.read_bytes() for p in root.rglob('*') if p.is_file()}


class ConsumerCheckTests(unittest.TestCase):
    def test_a_closed_pipe_socket_or_terminal_is_seen_without_writing(self):
        read, write = os.pipe()
        self.addCleanup(os.close, write)
        with open(write, 'w', closefd=False) as stream:
            gone = consumer_gone_check(stream)
            self.assertFalse(gone())
            os.close(read)
            self.assertTrue(gone())
        left, right = socket.socketpair()
        self.addCleanup(left.close)
        with open(left.fileno(), 'w', closefd=False) as stream:
            gone = consumer_gone_check(stream)
            self.assertFalse(gone())
            right.close()
            self.assertTrue(gone())
        master, slave = pty.openpty()
        self.addCleanup(os.close, slave)
        with open(slave, 'w', closefd=False) as stream:
            gone = consumer_gone_check(stream)
            self.assertFalse(gone())
            os.close(master)
            self.assertTrue(gone())

    def test_outputs_without_a_reader_never_count_as_gone(self):
        with tempfile.TemporaryFile('w') as stream:
            gone = consumer_gone_check(stream)
            self.assertTrue(gone is None or not gone())
        with open(os.devnull, 'w') as stream:
            gone = consumer_gone_check(stream)  # None where poll() cannot observe it (macOS)
            self.assertTrue(gone is None or not gone())
        self.assertIsNone(consumer_gone_check(object()))


class WatchLifetimeTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix='qt 01.15 ')
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve() / 'project'
        project = Project(self.root)
        project.command('initialize')
        for index in range(1, 6):
            project.command('add_task', dict(ident=f'01.0{index}', title=f'Item {index}'))

    def watch(self, *args, stdout=subprocess.PIPE):
        process = subprocess.Popen([sys.executable, '-m', 'queuetie', '--root', str(self.root), 'watch', '--json',
                                    *args], stdout=stdout, stderr=subprocess.PIPE, env=ENV)
        self.addCleanup(lambda: process.poll() is None and (process.kill(), process.wait()))
        self.addCleanup(process.stderr.close)
        return process

    def stops_after_consumer_loss(self, process):
        started = time.monotonic()
        process.stdout.close()
        code = process.wait(timeout=30)
        elapsed = time.monotonic() - started
        self.assertLess(elapsed, LIMIT)
        self.assertEqual((code, process.stderr.read()), (0, b''))

    def test_an_idle_watch_stops_when_its_pipe_reader_closes(self):
        before = files(self.root)
        process = self.watch('--interval', '0.25', '--limit', '100')
        start = json.loads(process.stdout.readline())
        self.assertEqual((start['ok'], start['data']['event']), (True, 'start'))
        time.sleep(0.6)  # several unchanged probes
        self.stops_after_consumer_loss(process)
        self.assertEqual(files(self.root), before)

    def test_a_long_interval_does_not_delay_noticing_the_loss(self):
        process = self.watch('--interval', '60')
        process.stdout.readline()
        self.stops_after_consumer_loss(process)

    def test_a_watch_that_has_reported_a_change_also_stops(self):
        process = self.watch('--interval', '0.1')
        process.stdout.readline()
        Project(self.root).command('note_task', dict(ident='01.01', message='Changed while watched.'))
        change = json.loads(process.stdout.readline())
        self.assertEqual(change['data']['event'], 'change')
        self.stops_after_consumer_loss(process)

    def test_a_watch_busy_probing_a_slow_tracker_stops_without_waiting_for_the_probe(self):
        # A probe of a large tracker under load can take seconds; simulate a 5-second one.
        script = ('import sys, time\nfrom queuetie import changes\noriginal = changes.probe\n'
                  'def slow(*args, **kwargs):\n    time.sleep(5)\n    return original(*args, **kwargs)\n'
                  'changes.probe = slow\nfrom queuetie.cli import main\nsys.exit(main(sys.argv[1:]))\n')
        process = subprocess.Popen([sys.executable, '-c', script, '--root', str(self.root), 'watch', '--json',
                                    '--interval', '0.05'], stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=ENV)
        self.addCleanup(lambda: process.poll() is None and (process.kill(), process.wait()))
        self.addCleanup(process.stderr.close)
        process.stdout.readline()
        time.sleep(0.5)  # inside the first slow probe
        self.stops_after_consumer_loss(process)

    def test_output_without_a_reader_keeps_watching_until_its_timeout(self):
        with open(os.devnull, 'w') as sink:
            started = time.monotonic()
            process = self.watch('--interval', '0.1', '--timeout', '1', stdout=sink)
            self.assertEqual(process.wait(timeout=30), 0)
        self.assertGreaterEqual(time.monotonic() - started, 0.9)


if __name__ == '__main__':
    unittest.main()
