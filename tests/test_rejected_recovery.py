"""27.01: rejection creation and commitment withdrawal survive real publication loss."""
from copy import deepcopy
import json
import multiprocessing
from pathlib import Path
import tempfile
from unittest import mock

from queuetie.commitments import disposition_tasks
from queuetie.disposition_state import intent_digest
from queuetie.errors import TaskError
from queuetie.notes import note_task
from queuetie.operations import add_task, change_state, edit_task, initialize
from queuetie.state_storage import decode_state
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker
from queuetie.validation import check_project
import test_unplanned_creation_recovery as capture_fixtures
import test_disposition_publication as transition_fixtures
from test_unplanned_commitment_recovery import killed_writer
from test_unplanned_commitment_freshness import _racing_command
from test_product import ProductCase
from disposition_storage_support import forbid_providers, managed
from unplanned_commitment_support import invoke

REJECT = ['disposition', '01.03', '--also', 'first', '01.02', '--to', 'rejected',
          '--reason', 'Decline the whole delivery café\r\nKeep the history.',
          '--clear-selection', '01.02', '--cancel-deferral', '01.03',
          '--detach-from-sequence', '01.01', '01.02', '01.03', '--reopen', 'first',
          '--request-id', 'rejection.27.01']
CREATE = ['add', '01.02', '--title', 'Declined café 雪', '--description', 'Retain this detail.  \r\n',
          '--aliases', 'declined', '--parent', 'parent', '--labels', 'review',
          '--disposition', 'rejected', '--reason', 'No implementation commitment.\r\nRetain rationale.']


class RejectedRecoveryTests(ProductCase):
    def fixture(self, root, creation):
        if creation:
            return capture_fixtures.UnplannedCreationRecoveryTests.create(self, root, views=True), list(CREATE)
        return transition_fixtures.DispositionPublicationTests.create(self, root, effects=True,
                    custom=True, crlf=True), list(REJECT)

    def ok(self, root, words):
        with forbid_providers():
            code, out, err = invoke(root, *words)
        self.assertEqual((code, err), (0, ''), out + err)
        return json.loads(out)['data']

    def interrupt(self, root, words, step=2, after=False):
        paths = []
        def write(path, text):
            paths.append(path)
            if len(paths) == step and not after: raise OSError('rejection publication boundary')
            atomic_write(path, text)
            if len(paths) == step and after: raise OSError('rejection publication boundary')
        with mock.patch('queuetie.operations.atomic_write', side_effect=write):
            code, out, err = invoke(root, *words)
        self.assertEqual((code, out), (2, ''), err)
        self.assertIn('rejection publication boundary', err)
        return paths

    def verify(self, root, before, creation, event=None):
        final = Tracker(root)
        self.assertIsNone(final.state.get('pending_planning'))
        self.assertEqual(len(final.state['planning_events']), len(before.state.get('planning_events', [])) + 1)
        actual = final.state['planning_events'][-1]
        self.assertFalse(actual['completion_evidence'])
        if event is not None: self.assertEqual(actual, event)
        self.assertEqual(final.file_bytes('done'), before.file_bytes('done'))
        for key in ('completions', 'notes', 'selections'):
            self.assertEqual(final.state.get(key), before.state.get(key))
        self.assertEqual(final.config.tasks.stat().st_mode & 0o777, 0o640)
        self.assertEqual(final.config.done.stat().st_mode & 0o777, 0o600)
        self.assertNotIn(b'\n', final.file_bytes('tasks').replace(b'\r\n', b''))
        for ident in (['01.02'] if creation else ['01.01', '01.02', '01.03']):
            status = final.status(ident)
            self.assertEqual(status['disposition'], 'rejected')
            self.assertFalse(status['selectable']); self.assertFalse(status['complete'])
            self.assertEqual(status['delivery_membership'], {'sequence': None, 'group_gates': []})
        if creation:
            self.assertTrue(final.tasks['G01.1'].done)
            self.assertEqual(actual['changes']['01.02'], {'before': None, 'after': 'rejected', 'changed': True})
            self.assertEqual(actual['source_context']['creation']['disposition'], 'rejected')
        else:
            self.assertEqual(final.sequences['delivery'].items, ())
            self.assertIsNone(final.state['current']); self.assertFalse(final.state['deferrals'])
            for ident in before.tasks:
                self.assertEqual(final.tasks[ident].description, before.tasks[ident].description)
        self.assertEqual(check_project(final, generated=True, strict_evidence=True)['warnings'], [])
        return final

    def test_before_and_after_each_creation_publication_boundary_retains_closed_history(self):
        for step in range(1, 6):  # intent, catalogue, settled state, TODO, configured pending view
            for after in (False, True):
                with self.subTest(step=step, after=after), tempfile.TemporaryDirectory() as directory:
                    root = Path(directory)
                    before, words = self.fixture(root, True)
                    paths = self.interrupt(root, words, step, after)
                    self.assertNotIn(before.config.done, paths)
                    state = decode_state(before.config.state.read_bytes(), 'task state')
                    event = state['pending_planning']['event'] if state.get('pending_planning') else next(iter(state.get('planning_events', [])), None)
                    self.ok(root, ['sync'])
                    if step == 1 and not after: self.ok(root, words)
                    self.verify(root, before, True, event)

    def test_before_and_after_each_rejection_boundary_applies_named_effects_once(self):
        for step in range(1, 5):
            for after in (False, True):
                with self.subTest(step=step, after=after), tempfile.TemporaryDirectory() as directory:
                    root = Path(directory)
                    before, words = self.fixture(root, False)
                    paths = self.interrupt(root, words, step, after)
                    self.assertNotIn(before.config.done, paths)
                    state = decode_state(before.config.state.read_bytes(), 'task state')
                    event = state['pending_planning']['event'] if state.get('pending_planning') else next(iter(state.get('planning_events', [])), None)
                    self.ok(root, words)
                    self.ok(root, ['sync'])
                    final = self.verify(root, before, False, event)
                    captured = managed(root)
                    self.assertFalse(self.ok(root, words)['changed'])
                    self.assertEqual(managed(root), captured)
                    self.assertEqual(len(final.state.get('lifecycle', [])), 1)

    def test_real_killed_creation_and_transition_writers_recover_exact_original_event(self):
        context = multiprocessing.get_context('spawn')
        for creation in (False, True):
            for step in (1, 2, 3):
                with self.subTest(creation=creation, step=step), tempfile.TemporaryDirectory() as directory:
                    root = Path(directory)
                    before, words = self.fixture(root, creation)
                    parent, child = context.Pipe()
                    process = context.Process(target=killed_writer, args=(root, words, step, child))
                    try:
                        process.start(); child.close()
                        self.assertTrue(parent.poll(60), 'writer did not reach durable boundary')
                        self.assertEqual(parent.recv(), ('durable', step))
                    finally:
                        if process.pid is not None: process.kill(); process.join(10)
                        parent.close(); child.close()
                    self.assertFalse(process.is_alive()); self.assertLess(process.exitcode, 0)
                    state = decode_state(before.config.state.read_bytes(), 'task state')
                    event = state['pending_planning']['event'] if state.get('pending_planning') else state['planning_events'][-1]
                    self.ok(root, ['sync'] if creation or step == 2 else words)
                    self.ok(root, ['sync'])
                    self.verify(root, before, creation, event)

    def test_creation_recipe_and_event_cannot_disagree_after_recomputed_intent_hash(self):
        for mutation in ('request', 'change', 'missing-reason', 'creation', 'retained'):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                before, words = self.fixture(root, True)
                if mutation == 'retained': self.ok(root, words)
                else: self.interrupt(root, words)
                state = decode_state(before.config.state.read_bytes(), 'task state')
                receipt = state.get('pending_planning')
                event = receipt['event'] if receipt else state['planning_events'][-1]
                if mutation == 'request': event['source_context']['request']['disposition'] = 'unplanned'
                elif mutation == 'change': event['changes']['01.02']['after'] = 'unplanned'
                elif mutation == 'missing-reason':
                    event['reason'] = event['source_context']['request']['reason'] = None
                elif mutation == 'creation':
                    receipt['creation']['disposition'] = event['source_context']['creation']['disposition'] = 'unplanned'
                else: event['source_context']['creation']['disposition'] = 'unplanned'
                if receipt: receipt['intent_sha256'] = intent_digest(receipt)
                atomic_write(before.config.state, json.dumps(state, ensure_ascii=False) + '\n')
                captured = managed(root)
                code, out, err = invoke(root, 'sync')
                self.assertEqual((code, out), (2, ''), err)
                self.assertEqual(managed(root), captured)

    def test_changed_recovery_inputs_are_never_overwritten_for_capture_or_rejection(self):
        for creation in (False, True):
            for key in ('tasks', 'todo', 'done', 'config', 'policy'):
                with self.subTest(creation=creation, key=key), tempfile.TemporaryDirectory() as directory:
                    root = Path(directory)
                    before, words = self.fixture(root, creation)
                    self.interrupt(root, words)
                    path = before.config.config_file if key == 'config' else getattr(before.config, key)
                    if key == 'policy': path.write_text('{"schema":1,"optional_groups":["90"]}\n')
                    else: path.write_bytes(path.read_bytes() + b'\n# Concurrent change must survive.\n')
                    captured = managed(root)
                    for request in (['sync'], words):
                        code, out, err = invoke(root, *request)
                        self.assertEqual((code, out), (2, ''), err)
                        self.assertEqual(managed(root), captured)

    def test_pending_rejection_refuses_another_intent_and_survives_repeated_recovery_loss(self):
        before, words = self.fixture(self.root, False)
        self.interrupt(self.root, words)
        original = decode_state(before.config.state.read_bytes(), 'task state')['pending_planning']['event']
        for request in ([*words[:-1], 'different.request'], ['note', '02.01', '-m', 'Not yet'],
                        ['add', '03.01', '--title', 'Not yet', '--disposition', 'rejected', '--reason', 'Different intent']):
            captured = managed(self.root)
            code, out, err = invoke(self.root, *request)
            self.assertEqual((code, out), (2, ''), err)
            self.assertEqual(managed(self.root), captured)
        self.interrupt(self.root, ['sync'], 1, True)
        self.ok(self.root, ['sync'])
        self.verify(self.root, before, False, original)

    def test_affected_revision_refuses_changed_definition_but_preserves_unrelated_notes(self):
        initialize(self.root)
        add_task(self.root, '01.01', title='Candidate')
        add_task(self.root, '02.01', title='Independent')
        _, preview = disposition_tasks(self.root, ['01.01'], 'rejected', reason='Decline', dry_run=True)
        note_task(self.root, '02.01', message='Independent evidence')
        preserved_notes = deepcopy(Tracker(self.root).state['notes'])
        disposition_tasks(self.root, ['01.01'], 'rejected', reason='Decline', expected_revision=preview['revision'])
        self.assertEqual(Tracker(self.root).state['notes'], preserved_notes)
        _, preview = disposition_tasks(self.root, ['02.01'], 'rejected', reason='Decline second', dry_run=True)
        edit_task(self.root, '02.01', changes={'description': 'Changed after review'})
        captured = managed(self.root)
        with self.assertRaises(TaskError) as raised:
            disposition_tasks(self.root, ['02.01'], 'rejected', reason='Decline second', expected_revision=preview['revision'])
        self.assertEqual(raised.exception.details['reason'], 'stale_revision')
        self.assertEqual(managed(self.root), captured)

    def test_real_concurrent_identical_rejections_commit_exactly_once(self):
        initialize(self.root); add_task(self.root, '01.01', title='Candidate', aliases=['idea'])
        context = multiprocessing.get_context('spawn')
        words = ['idea', '--to', 'rejected', '--reason', 'Decline explicitly', '--request-id', 'race.rejection']
        pairs = [context.Pipe(), context.Pipe()]
        processes = [context.Process(target=_racing_command, args=(self.root, pair[1], words)) for pair in pairs]
        results = []
        try:
            for process, pair in zip(processes, pairs): process.start(); pair[1].close()
            for pair in pairs:
                self.assertTrue(pair[0].poll(60)); self.assertEqual(pair[0].recv(), ('captured',))
            for pair in pairs: pair[0].send('release')
            for pair in pairs:
                self.assertTrue(pair[0].poll(60)); results.append(pair[0].recv())
        finally:
            for process in processes:
                if process.pid is not None:
                    process.join(10)
                    if process.is_alive(): process.kill(); process.join(10)
            for pair in pairs: pair[0].close(); pair[1].close()
        for process, result in zip(processes, results):
            self.assertEqual(process.exitcode, 0)
            self.assertEqual(result[0], 'result')
            code, out, err = result[1]
            self.assertEqual((code, err), (0, ''), out + err)
        tracker = Tracker(self.root)
        self.assertEqual(len(tracker.state['planning_events']), 1)
        self.assertEqual(tracker.tasks['01.01'].disposition, 'rejected')
        self.assertEqual(tracker.state['completions'], {})
        self.assertEqual(check_project(tracker, generated=True, strict_evidence=True)['warnings'], [])
