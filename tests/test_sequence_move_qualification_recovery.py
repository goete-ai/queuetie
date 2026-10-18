"""25.06: abrupt CLI death, competing recoverers and interrupted recovery.

The earlier publication suites own exception injection at every replacement.
These cases qualify a different boundary: a real process disappears with no
cleanup or acknowledgement, and independent CLI processes must converge on the
same compound intent without inventing completion or duplicating child events.
"""
from copy import deepcopy
import json
import os
from pathlib import Path
import select
import subprocess
import sys

from queuetie.notes import note_task
from queuetie.tracker import Tracker
from queuetie.validation import check_project
# Stored state may share planning evidence by reference; compare decoded state.
from queuetie.state_storage import decode_state
from sequence_transfer_composition_support import rich, withdrawal
from sequence_transfer_support import managed
from test_product import ProductCase, ROOT


DRIVER = Path(__file__).with_name('sequence_move_qualification_recovery_process.py')


class SequenceMoveQualificationRecoveryTests(ProductCase):
    def setUp(self):
        super().setUp()
        rich(self.root, custom=True)
        note_task(self.root, '01.01', message='Preserve completed-cycle progress café.',
                  request_id='qualification-recovery-completed-note')
        note_task(self.root, '09.02', message='Preserve independent retained progress.',
                  request_id='qualification-recovery-independent-note')
        self.before = Tracker(self.root)
        self.request = withdrawal(self.before, key='qualification:25.06:recovery')
        self.request_path = self.root / 'compound-request.json'
        self.request_path.write_text(json.dumps(self.request), encoding='utf-8')
        self.original_state = deepcopy(self.before.state)
        self.journal = self.before.config.done.read_bytes()
        self.processes = []
        self.descriptors = []
        self.addCleanup(self.cleanup_processes)

    def cleanup_processes(self):
        for process in self.processes:
            if process.poll() is None:
                process.kill()
            process.communicate(timeout=10)
        for descriptor in self.descriptors:
            os.close(descriptor)

    def command(self, kind):
        fields = (['move', '--request-file', str(self.request_path)] if kind == 'move' else ['sync'])
        return ['--root', str(self.root), *fields, '--json']

    def launch(self, mode, *, kind='move'):
        ready_read, ready_write = os.pipe()
        release_read, release_write = os.pipe()
        self.descriptors.extend([ready_read, release_write])
        env = dict(os.environ, PYTHONPATH=os.pathsep.join([str(ROOT / 'src'), str(ROOT / 'tests')]))
        try:
            process = subprocess.Popen(
                [sys.executable, str(DRIVER), mode, str(ready_write), str(release_read),
                 *self.command(kind)], cwd=self.root, env=env, stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                pass_fds=(ready_write, release_read))
        finally:
            os.close(ready_write)
            os.close(release_read)
        self.processes.append(process)
        return process, ready_read, release_write

    def reached(self, child):
        process, descriptor, _ = child
        self.assertTrue(select.select([descriptor], [], [], 30)[0],
                        'CLI process did not reach its deterministic barrier')
        raw = os.read(descriptor, 4096)
        if not raw:
            out, err = process.communicate(timeout=10)
            self.fail('CLI exited before its barrier: ' + out + err)
        return json.loads(raw)

    def release(self, child):
        os.write(child[2], b'R')

    def finish(self, child, *, code=0):
        process = child[0]
        out, err = process.communicate(timeout=30)
        self.assertEqual(process.returncode, code, out + err)
        self.assertEqual(err if code == 0 else out, '')
        self.assertNotIn('Traceback', out + err)
        envelope = json.loads(out if code == 0 else err)
        self.assertEqual(envelope['exit_code'], code)
        self.assertEqual(envelope['ok'], code == 0)
        return envelope['data'] if code == 0 else envelope['error']

    def kill_after(self, stage):
        child = self.launch('publish:' + str(stage))
        reached = self.reached(child)
        self.assertEqual(reached['phase'], 'published')
        self.assertEqual(reached['stage'], stage)
        expected = self.before.config.tasks if stage == 2 else self.before.config.state
        self.assertEqual(reached['filename'], expected.name)
        child[0].kill()
        out, err = child[0].communicate(timeout=10)
        self.assertLess(child[0].returncode, 0)
        self.assertEqual(out + err, '', 'an interrupted writer cannot report successful delivery')
        state = decode_state(self.before.config.state.read_bytes(), 'task-state.json')
        event = (state['pending_transfer']['event'] if state.get('pending_transfer')
                 else state['sequence_transfers'][-1])
        self.assertFalse(event['completion_evidence'])
        self.assertEqual(self.before.config.done.read_bytes(), self.journal)
        self.assertEqual(state['completions'], self.original_state['completions'])
        return event

    def assert_settled(self, event):
        tracker = Tracker(self.root)
        state = tracker.state
        self.assertIsNone(state['pending_transfer'])
        self.assertIsNone(state['pending_planning'])
        self.assertEqual(state['sequence_transfers'], [event])
        self.assertEqual(state['planning_events'], [event['composition']['planning_event']])
        self.assertEqual(state['lifecycle'], [*self.original_state['lifecycle'],
                                              event['composition']['correction_event']])
        self.assertEqual(state['notes'], self.original_state['notes'])
        self.assertEqual(state['completions'], self.original_state['completions'])
        self.assertEqual(state['selections'], self.original_state['selections'])
        self.assertEqual(tracker.config.done.read_bytes(), self.journal)
        self.assertIsNone(state['current'])
        self.assertEqual(state['deferrals'], {'09.02': self.original_state['deferrals']['09.02']})
        self.assertEqual(state['deferral_events'][:-1], self.original_state['deferral_events'])
        self.assertEqual(tracker.tasks['01.01'].disposition, 'unplanned')
        self.assertEqual(tracker.tasks['03.01'].disposition, 'unplanned')
        self.assertFalse(tracker.tasks['01.01'].done)
        self.assertFalse(tracker.tasks['G01.1'].done)
        self.assertFalse(tracker.tasks['04.01'].done)
        self.assertTrue(tracker.tasks['G02.1'].done)
        self.assertTrue(tracker.tasks['09.01'].done)
        self.assertEqual(tracker.sequences['alpha'].items, ('G01.1',))
        for field in ('items', 'title', 'description'):
            self.assertEqual(getattr(tracker.sequences['beta'], field),
                             getattr(self.before.sequences['beta'], field))
        self.assertEqual(set(tracker.tasks), set(self.before.tasks))
        for ident, task in tracker.tasks.items():
            old = self.before.tasks[ident]
            self.assertEqual((task.title, task.description), (old.title, old.description))
            self.assertEqual({k: v for k, v in task.metadata.items() if k != 'disposition'},
                             {k: v for k, v in old.metadata.items() if k != 'disposition'})
        for key in ('tasks', 'done', 'state'):
            self.assertEqual(tracker.config.path(key).stat().st_mode & 0o777, 0o640)
        check_project(tracker, generated=True, strict_evidence=True)
        verified = self.cli('check', '--generated', '--strict-evidence', '--json')
        self.assertTrue(json.loads(verified.stdout)['ok'])

    def kill_and_race(self, stage, second):
        event = self.kill_after(stage)
        captured = managed(self.root)
        if stage < 3:
            refused = self.cli('status', '--json', expected=2)
            self.assertEqual(json.loads(refused.stderr)['error']['code'], 'recovery_pending')
            self.assertEqual(managed(self.root), captured)
        else:
            # Final native authority exists, but no generated repair may be
            # silently claimed by an already-applied move receipt.
            refused = self.cli('check', '--generated', '--json', expected=2)
            self.assertFalse(json.loads(refused.stderr)['ok'])
            self.assertEqual(managed(self.root), captured)
        if stage == 3:
            # An exact retry is already settled and deliberately never locks.
            retry = self.cli('move', '--request-file', self.request_path, '--json')
            report = json.loads(retry.stdout)['data']
            self.assertTrue(report['already_applied'])
            self.assertEqual(report['operation_id'], event['operation_id'])
            self.assertEqual(managed(self.root), captured)
            first = self.launch('lock', kind='sync')
        else:
            first = self.launch('lock')
        # A settled retry never requests a writer lock, even while a separate
        # sync is preparing to repair views. The descriptor closes without a
        # lock notification, proving that this is the write-free receipt path.
        if stage == 3 and second == 'move':
            self.assertEqual(self.reached(first), {'phase': 'before_lock'})
            peer = self.launch('lock')
            retry = self.finish(peer)
            self.assertTrue(retry['already_applied'])
            self.assertEqual(retry['operation_id'], event['operation_id'])
            self.assertTrue(select.select([peer[1]], [], [], 5)[0])
            self.assertEqual(os.read(peer[1], 4096), b'')
            self.assertEqual(managed(self.root), captured)
            self.release(first)
            self.finish(first)
            self.assert_settled(event)
            return
        # Pending cases prove both requests captured the same pending state;
        # once settled, two sync writers serialize the generated repair.
        peer = self.launch('lock', kind=second)
        self.assertEqual(self.reached(first), {'phase': 'before_lock'})
        self.assertEqual(self.reached(peer), {'phase': 'before_lock'})
        self.release(first)
        self.release(peer)
        left, right = self.finish(first), self.finish(peer)
        if stage < 3:
            self.assertEqual(left['operation_id'], event['operation_id'])
            self.assertFalse(left['completion_evidence'])
            self.assertTrue(left['recovered'] or left['already_applied'])
            if second == 'move':
                self.assertEqual(right['operation_id'], event['operation_id'])
                self.assertEqual(sorted([left['recovered'], right['recovered']]), [False, True])
                self.assertEqual(sorted([left['already_applied'], right['already_applied']]), [False, True])
        self.assert_settled(event)

    def test_recovery_can_itself_be_interrupted_after_each_remaining_authority(self):
        event = self.kill_after(1)
        for pending in (True, False):
            failure = self.finish(self.launch('raise:1'), code=2)
            self.assertEqual(failure['code'], 'io_error')
            self.assertEqual(failure['details']['publication'], 'may-have-started')
            self.assertIn('sync', failure['details']['recovery'])
            state = decode_state(self.before.config.state.read_bytes(), 'task-state.json')
            self.assertEqual(state.get('pending_transfer') is not None, pending)
            stored = state['pending_transfer']['event'] if pending else state['sequence_transfers'][-1]
            self.assertEqual(stored, event)
            self.assertEqual(state['completions'], self.original_state['completions'])
            self.assertEqual(self.before.config.done.read_bytes(), self.journal)
        captured = managed(self.root)
        retry = self.cli('move', '--request-file', self.request_path, '--json')
        self.assertTrue(json.loads(retry.stdout)['data']['already_applied'])
        self.assertEqual(managed(self.root), captured)
        self.cli('check', '--generated', '--json', expected=2)
        self.cli('sync', '--json')
        self.assert_settled(event)

    def test_competing_recoverers_refuse_changed_authority_then_recover_same_intent(self):
        event = self.kill_after(2)
        original = self.before.config.done.read_bytes()
        self.before.config.done.write_bytes(original + b'\nExternal retained journal text.\n')
        edited = managed(self.root)
        first, peer = self.launch('lock'), self.launch('lock', kind='sync')
        self.assertEqual(self.reached(first), {'phase': 'before_lock'})
        self.assertEqual(self.reached(peer), {'phase': 'before_lock'})
        self.release(first)
        self.release(peer)
        for child in (first, peer):
            error = self.finish(child, code=2)
            self.assertEqual(error['code'], 'conflict')
        self.assertEqual(managed(self.root), edited)
        state = decode_state(self.before.config.state.read_bytes(), 'task-state.json')
        self.assertEqual(state['pending_transfer']['event'], event)
        self.assertFalse(state.get('planning_events'))
        self.assertEqual(state['lifecycle'], self.original_state['lifecycle'])
        self.before.config.done.write_bytes(original)
        self.cli('sync', '--json')
        self.assert_settled(event)


for _stage in (1, 2, 3):
    for _second in ('move', 'sync'):
        def bind(stage, second):
            def test(self):
                self.kill_and_race(stage, second)
            return test
        setattr(SequenceMoveQualificationRecoveryTests,
                f'test_abrupt_death_after_stage_{_stage}_with_{_second}_peer', bind(_stage, _second))
