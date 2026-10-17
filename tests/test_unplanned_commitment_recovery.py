"""26.02 public-command publication boundaries and killed-writer recovery."""
from copy import deepcopy
import json
import multiprocessing
from pathlib import Path
import tempfile
import time
from unittest import mock

from queuetie.operations import change_state
from queuetie.state_storage import decode_state
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker
from queuetie.validation import check_project
import test_disposition_publication as fixtures
from disposition_storage_support import managed
from unplanned_commitment_support import CommitmentCase, invoke


WITHDRAW = ['disposition', '01.03', '--also', 'first', '01.02', '--to', 'unplanned',
            '--reason', 'Review the whole delivery', '--clear-selection', '01.02',
            '--cancel-deferral', '01.03', '--detach-from-sequence', '01.01', '01.02', '01.03',
            '--reopen', 'first', '--request-id', 'public.withdraw']
PLAN = ['disposition', '01.02', '--also', 'first', '01.03', '--to', 'planned',
        '--reason', 'Make a fresh commitment', '--in-sequence', 'delivery', '--at-end',
        '--request-id', 'public.plan']


def killed_writer(root, words, step, connection):
    count = 0
    def writer(path, text):
        nonlocal count
        count += 1
        atomic_write(path, text)
        if count == step:
            connection.send(('durable', step))
            while True:
                time.sleep(60)
    try:
        with mock.patch('queuetie.operations.atomic_write', side_effect=writer):
            connection.send(('unexpected-return', invoke(root, *words)))
    finally:
        connection.close()


class UnplannedCommitmentRecoveryTests(CommitmentCase):
    def fixture(self, root, direction):
        original = fixtures.DispositionPublicationTests.create(self, root, effects=True, custom=True, crlf=True)
        if direction == 'planned':
            self.ok(root, WITHDRAW)
        return original, Tracker(root), list(PLAN if direction == 'planned' else WITHDRAW)

    def ok(self, root, words):
        code, out, err = invoke(root, *words)
        self.assertEqual((code, err), (0, ''), out + err)
        return json.loads(out)['data']

    def interrupt(self, root, words, step, after):
        paths = []
        def writer(path, text):
            paths.append(path)
            if len(paths) == step and not after:
                raise OSError('public planning boundary')
            atomic_write(path, text)
            if len(paths) == step and after:
                raise OSError('public planning boundary')
        with mock.patch('queuetie.operations.atomic_write', side_effect=writer):
            code, out, err = invoke(root, *words)
        self.assertEqual((code, out), (2, ''), out + err)
        self.assertIn('public planning boundary', err)
        return paths

    def verify(self, root, original, before, direction, retained_event=None):
        final = Tracker(root)
        self.assertIsNone(final.state.get('pending_planning'))
        self.assertEqual(len(final.state['planning_events']), len(before.state.get('planning_events', [])) + 1)
        event = final.state['planning_events'][-1]
        if retained_event is not None:
            self.assertEqual(event, retained_event)
        self.assertFalse(event['completion_evidence'])
        for ident in ('01.01', '01.02', '01.03'):
            self.assertEqual(final.tasks[ident].disposition, direction)
            self.assertFalse(final.tasks[ident].done)
            self.assertEqual(final.tasks[ident].description, original.tasks[ident].description)
        self.assertEqual(final.tasks['01.01'].model_override, original.tasks['01.01'].model_override)
        self.assertEqual(final.tasks['02.01'].body, original.tasks['02.01'].body)
        self.assertEqual(final.state['notes'], original.state['notes'])
        self.assertEqual(final.state['completions'], original.state['completions'])
        self.assertEqual(final.state['selections'], original.state['selections'])
        self.assertIsNone(final.state['current'])
        self.assertFalse(final.state['deferrals'])
        self.assertEqual(final.config.done.read_bytes(), original.file_bytes('done'))
        self.assertEqual(final.config.tasks.stat().st_mode & 0o777, 0o640)
        self.assertNotIn(b'\n', final.config.tasks.read_bytes().replace(b'\r\n', b''))
        self.assertEqual(final.sequences['delivery'].items,
                         ('01.02', '01.01', '01.03') if direction == 'planned' else ())
        self.assertEqual(check_project(final, generated=True, strict_evidence=True)['result'], 'ok')
        return final

    def test_both_directions_before_and_after_every_write_with_exact_retry_and_sync(self):
        for direction in ('unplanned', 'planned'):
            for recovery in ('retry', 'sync'):
                for step in (1, 2, 3, 4):
                    for after in (False, True):
                        with self.subTest(direction=direction, recovery=recovery, step=step, after=after), \
                                tempfile.TemporaryDirectory(prefix='qt public planning boundary ') as folder:
                            root = Path(folder)
                            original, before, words = self.fixture(root, direction)
                            writes = self.interrupt(root, words, step, after)
                            self.assertEqual(writes, [before.config.state, before.config.tasks,
                                                      before.config.state, before.config.todo][:step])
                            state = decode_state(before.config.state.read_bytes(), 'task state')
                            pending = state.get('pending_planning')
                            events = state.get('planning_events', [])
                            event = pending['event'] if pending else (
                                events[-1] if len(events) > len(before.state.get('planning_events', [])) else None)
                            if recovery == 'sync':
                                self.ok(root, ['sync'])
                                if event is None:
                                    self.ok(root, words)
                            else:
                                captured = managed(root)
                                self.ok(root, words)
                                if pending is None and event is not None:
                                    self.assertEqual(managed(root), captured, 'committed retry must not silently repair TODO')
                                    self.ok(root, ['sync'])
                            self.verify(root, original, before, direction, event)
                            settled = managed(root)
                            self.assertTrue(self.ok(root, words)['already_applied'])
                            self.ok(root, ['sync'])
                            self.assertEqual(managed(root), settled)

    def test_pending_blocks_read_preview_and_different_public_commands(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            original, before, words = self.fixture(root, 'unplanned')
            self.interrupt(root, words, 2, False)
            for request in (['status'], ['plan'], ['check', '--generated'], [*words, '--dry-run'],
                            ['disposition', '02.01', '--to', 'unplanned', '--reason', 'Other request'],
                            [*words[:-1], 'different.key'], ['note', '02.01', '-m', 'Later']):
                captured = managed(root)
                code, out, err = invoke(root, *request)
                self.assertEqual((code, out), (2, ''), err)
                self.assertEqual(managed(root), captured)
            self.ok(root, words)
            self.verify(root, original, before, 'unplanned')

    def test_changed_recovery_inputs_are_never_overwritten_by_retry_or_sync(self):
        for key in ('tasks', 'todo', 'done', 'state', 'config', 'policy'):
            with self.subTest(input=key), tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                _, before, words = self.fixture(root, 'planned')
                self.interrupt(root, words, 2, False)
                path = before.config.config_file if key == 'config' else getattr(before.config, key)
                if key == 'state':
                    value = decode_state(path.read_bytes(), 'task state')
                    value['current'] = dict(task='02.01', reason='Independent input', at_commit=None)
                    atomic_write(path, json.dumps(value) + '\n')
                elif key == 'policy':
                    atomic_write(path, '{"schema":1,"optional_groups":["90"]}\n')
                else:
                    path.write_bytes(path.read_bytes() + b'\n# Preserve this edit.\n')
                captured = managed(root)
                for request in (words, ['sync']):
                    code, out, err = invoke(root, *request)
                    self.assertEqual((code, out), (2, ''), err)
                    self.assertEqual(managed(root), captured)

    def test_unkeyed_pending_sequence_reentry_recovers_before_and_after_catalogue_write(self):
        for step in (1, 2):
            with self.subTest(step=step), tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                original, before, words = self.fixture(root, 'planned')
                words = words[:-2]
                self.interrupt(root, words, step, True)
                pending = decode_state(before.config.state.read_bytes(), 'task state')['pending_planning']
                self.assertTrue(self.ok(root, words)['recovered'])
                self.verify(root, original, before, 'planned', pending['event'])

    def test_real_abruptly_killed_cli_writers_recover_both_directions_without_false_completion(self):
        context = multiprocessing.get_context('spawn')
        for direction in ('unplanned', 'planned'):
            for step, recovery in ((1, 'retry'), (2, 'sync'), (3, 'retry')):
                with self.subTest(direction=direction, step=step, recovery=recovery), \
                        tempfile.TemporaryDirectory(prefix='qt killed public writer ') as folder:
                    root = Path(folder)
                    original, before, words = self.fixture(root, direction)
                    parent, child = context.Pipe()
                    process = context.Process(target=killed_writer, args=(root, words, step, child))
                    try:
                        process.start(); child.close()
                        self.assertTrue(parent.poll(60), 'writer failed to reach durable boundary')
                        self.assertEqual(parent.recv(), ('durable', step))
                    finally:
                        if process.pid is not None:
                            process.kill(); process.join(10)
                        parent.close(); child.close()
                    self.assertFalse(process.is_alive())
                    self.assertLess(process.exitcode, 0)
                    state = decode_state(before.config.state.read_bytes(), 'task state')
                    event = (state['pending_planning']['event'] if state.get('pending_planning')
                             else state['planning_events'][-1])
                    self.ok(root, words if recovery == 'retry' else ['sync'])
                    if step == 3:
                        self.ok(root, ['sync'])
                    self.verify(root, original, before, direction, event)
