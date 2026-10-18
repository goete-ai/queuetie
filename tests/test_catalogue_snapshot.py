"""Comparisons capture definitions coherently without importing another project's state."""
from datetime import date
import fcntl
import json
import multiprocessing
from pathlib import Path
from unittest import mock

from queuetie.comparison import compare_catalogues
from queuetie.config import Config
from queuetie.errors import TaskError
from queuetie.operations import initialize, add_task
from queuetie.snapshots import capture_catalogue
from queuetie.storage import atomic_write, snapshot, state_lock
from queuetie.tracker import Tracker
from test_product import ProductCase


def _hold_writer(root, pipe):
    try:
        with state_lock(root):
            path = Path(root)/'TASKS.md'
            atomic_write(path, path.read_text().replace('First', 'Updated'))
            pipe.send('holding')
            assert pipe.recv() == 'release'
        pipe.send('released')
    finally:
        pipe.close()


def _capture_reader(root, pipe):
    flock = fcntl.flock
    def observed(fd, operation):
        pipe.send('locking')
        return flock(fd, operation)
    try:
        with mock.patch('queuetie.snapshots.fcntl.flock', side_effect=observed):
            pipe.send(capture_catalogue(root, Path(root)/'TASKS.md'))
    finally:
        pipe.close()


class CatalogueSnapshotTests(ProductCase):
    def incoming(self):
        self.setup_tasks()
        root = self.root/'incoming'
        initialize(root)
        (root/'TASKS.md').write_bytes((self.root/'TASKS.md').read_bytes())
        return root

    def test_missing_or_corrupt_incoming_state_and_outputs_are_not_dependencies(self):
        root = self.incoming()
        local = Tracker(self.root)
        for raw in (None, b'{broken', b'\xff', b'{"pending_completion":"incomplete"}'):
            with self.subTest(raw=raw):
                path = root/'task-state.json'
                path.unlink(missing_ok=True)
                if raw is not None:
                    path.write_bytes(raw)
                (root/'DONE.md').unlink(missing_ok=True)
                (root/'TODO.md').write_bytes(b'\xff')
                before = self.files()
                self.assertFalse(any(compare_catalogues(local, root/'TASKS.md').values()))
                result = self.cli('compare', str(root/'TASKS.md'), '--json')
                self.assertTrue(json.loads(result.stdout)['ok'])
                self.assertEqual(before, self.files())

    def test_incoming_policy_is_not_read_or_used_for_graph_validation(self):
        initialize(self.root)
        add_task(self.root, '90.01', title='Ordinary required work')
        add_task(self.root, '01.01', title='Depends on work', requires=['90.01'])
        local = Tracker(self.root)
        root = self.root/'incoming'; initialize(root)
        (root/'TASKS.md').write_bytes((self.root/'TASKS.md').read_bytes())
        for raw in (b'{"schema":1,"optional_groups":["90"]}', b'{broken policy'):
            (root/'task-policy.json').write_bytes(raw)
            self.assertFalse(any(compare_catalogues(local, root/'TASKS.md').values()))

    def test_capture_reads_only_configuration_and_requested_catalogue(self):
        root = self.incoming()
        local = Tracker(self.root)
        read = Path.read_bytes
        observed = []
        def constrained(path):
            self.assertIn(Path(path).resolve(), [(root/'queuetie.toml').resolve(), (root/'TASKS.md').resolve()])
            observed.append(path)
            return read(path)
        with mock.patch('pathlib.Path.read_bytes', constrained), mock.patch('queuetie.snapshots.git_head', side_effect=AssertionError('unneeded Git read')):
            self.assertFalse(any(compare_catalogues(local, root/'TASKS.md').values()))
        self.assertIn((root/'TASKS.md').resolve(), [Path(p).resolve() for p in observed])

    def test_incoming_bad_graph_still_fails_under_local_policy(self):
        root = self.incoming()
        path = root/'TASKS.md'
        path.write_text(path.read_text().replace('"requires": []', '"requires": ["99.99"]', 1))
        before = self.files()
        self.cli('compare', str(path), '--json', expected=2)
        self.assertEqual(before, self.files())

    def test_missing_lock_is_not_created(self):
        root = self.incoming()
        (root/'.task-state.lock').unlink()
        before = self.files()
        self.assertEqual(capture_catalogue(root, root/'TASKS.md'), (root/'TASKS.md').read_bytes())
        self.assertEqual(before, self.files())
        self.assertFalse((root/'.task-state.lock').exists())

    def test_binding_change_rejected_instead_of_selecting_different_file(self):
        root = self.incoming()
        config = Config.load(root)
        changed = Config(root, {**config.names, 'tasks': 'OTHER.md'})
        (root/'OTHER.md').write_text('# Not the requested input\n')
        (root/'queuetie.toml').write_text(changed.text())
        before = self.files()
        with self.assertRaisesRegex(TaskError, 'binding changed') as caught:
            capture_catalogue(root, root/'TASKS.md')
        self.assertEqual(caught.exception.code, 'conflict')
        self.assertEqual(before, self.files())

    def test_observable_content_edits_retry_then_fail_without_writes(self):
        root = self.incoming()
        calls = 0
        def changing(paths):
            nonlocal calls
            calls += 1
            value = snapshot(paths)
            path = root/'TASKS.md'; path.write_bytes(path.read_bytes() + b'\n')
            return value
        with mock.patch('queuetie.snapshots.snapshot', side_effect=changing):
            with self.assertRaisesRegex(TaskError, 'changed repeatedly'):
                capture_catalogue(root, root/'TASKS.md')
        self.assertEqual(calls, 6)

    def test_cooperating_writer_completes_before_comparison_capture(self):
        self.setup_tasks()
        context = multiprocessing.get_context('spawn')
        wp, wc = context.Pipe(); rp, rc = context.Pipe()
        writer = context.Process(target=_hold_writer, args=(self.root, wc))
        reader = context.Process(target=_capture_reader, args=(self.root, rc))
        try:
            writer.start(); self.assertTrue(wp.poll(15)); self.assertEqual(wp.recv(), 'holding')
            reader.start(); self.assertTrue(rp.poll(15)); self.assertEqual(rp.recv(), 'locking')
            self.assertFalse(rp.poll())
            wp.send('release'); self.assertTrue(wp.poll(15)); self.assertEqual(wp.recv(), 'released')
            self.assertTrue(rp.poll(15)); self.assertIn(b'Updated', rp.recv())
        finally:
            for process in (writer, reader):
                if process.pid:
                    process.join(5)
                    if process.is_alive(): process.kill(); process.join(5)
            for pipe in (wp,wc,rp,rc): pipe.close()
        self.assertEqual(writer.exitcode, 0); self.assertEqual(reader.exitcode, 0)

    def test_semantic_snapshot_reuses_callers_captured_day(self):
        root = self.incoming()
        local = Tracker(self.root, _today=date(2026, 1, 1))
        with mock.patch('queuetie.clock.today_utc', side_effect=AssertionError('new day captured')):
            self.assertFalse(any(compare_catalogues(local, root/'TASKS.md').values()))
