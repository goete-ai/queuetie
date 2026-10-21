"""26.01 native capture publication: real boundaries and hostile receipts."""
from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path
import stat
import tempfile
from unittest import mock

from queuetie.catalogue import read_tasks
from queuetie.completion_state import digest
from queuetie.disposition_state import intent_digest
from queuetie.errors import TaskError
from queuetie.notes import note_task
from queuetie.operations import add_task, change_state, done_task, initialize
from queuetie.state_storage import decode_state, dumps_state
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker
from queuetie.validation import check_project

from disposition_storage_support import PATHS, forbid_providers, managed, store
from test_product import ProductCase


class UnplannedCreationRecoveryTests(ProductCase):
    def create(self, root=None, *, views=False):
        root = root or self.root
        initialize(root, paths=PATHS, optional_groups=['20'])
        add_task(root, '01.01', title='Accepted parent', aliases=['parent'])
        note_task(root, '01.01', message='Retain this observation.')
        done_task(root, '01.01', message='Retain actual completion evidence.')
        add_task(root, 'G01.1', title='Closed gate')
        done_task(root, 'G01.1', message='Gate accepted its committed scope.')
        tracker = Tracker(root)
        if views:
            config = root / 'queuetie.toml'
            config.write_bytes(config.read_bytes() + b'\n[views]\npending = "Roadmap.md"\n')
        atomic_write(tracker.config.tasks, tracker.catalogue_text.replace('\n', '\r\n'))
        tracker.config.tasks.chmod(0o640)
        tracker.config.state.chmod(0o600)
        tracker.config.done.chmod(0o600)
        change_state(root, 'sync')
        return Tracker(root)

    def capture(self, root=None, **kwargs):
        options = dict(title='Review café 雪', description='  Preserve indentation.  \r\n\r\nSecond line.  ',
                       aliases=['idea'], labels=['review'], parent='parent', disposition='unplanned',
                       reason='  Capture for review.\r\nNo delivery promise.  ')
        options.update(kwargs)
        return add_task(root or self.root, '01.02', **options)

    def interrupt(self, root=None, *, step=2, after=False):
        paths = []
        def writer(path, text):
            paths.append(path)
            if len(paths) == step and not after:
                raise OSError('native capture publication boundary')
            atomic_write(path, text)
            if len(paths) == step and after:
                raise OSError('native capture publication boundary')
        with mock.patch('queuetie.operations.atomic_write', side_effect=writer):
            with self.assertRaisesRegex(OSError, 'native capture publication boundary'):
                self.capture(root)
        return paths

    def assert_refused_unchanged(self, call, root=None):
        root = root or self.root
        before = managed(root)
        with self.assertRaises(TaskError) as raised:
            call()
        self.assertEqual(before, managed(root))
        return raised.exception

    def rewrite_receipt(self, tracker, transform):
        state = decode_state(tracker.config.state.read_bytes(), 'state')
        transform(state['pending_planning'])
        state['pending_planning']['intent_sha256'] = intent_digest(state['pending_planning'])
        atomic_write(tracker.config.state, dumps_state(state))

    def test_before_and_after_each_publication_boundary_sync_preserves_old_history(self):
        for step in range(1, 5):
            for after in (False, True):
                with self.subTest(step=step, after=after), tempfile.TemporaryDirectory() as folder:
                    root = Path(folder)
                    original = self.create(root)
                    done = original.config.done.read_bytes()
                    preserved = {key: deepcopy(original.state.get(key)) for key in
                                 ('completions', 'lifecycle', 'notes', 'selections', 'deferrals')}
                    paths = self.interrupt(root, step=step, after=after)
                    self.assertEqual(paths, [original.config.state, original.config.tasks,
                                             original.config.state, original.config.todo][:step])
                    self.assertNotIn(original.config.done, paths)
                    state = decode_state(original.config.state.read_bytes(), 'state')
                    receipt = state.get('pending_planning')
                    captured = receipt['event'] if receipt else next(iter(state.get('planning_events', ())), None)
                    tasks = read_tasks(original.config.tasks)
                    published = step > 2 or step == 2 and after
                    self.assertEqual('01.02' in tasks, published)
                    if receipt is not None:
                        self.assert_refused_unchanged(lambda: Tracker(root), root)
                    with forbid_providers():
                        change_state(root, 'sync')
                        if step == 1 and not after:
                            self.assertNotIn('01.02', Tracker(root).tasks)
                            self.capture(root)
                    final = Tracker(root)
                    self.assertEqual(final.tasks['01.02'].disposition, 'unplanned')
                    self.assertTrue(final.tasks['G01.1'].done)
                    self.assertEqual(final.config.done.read_bytes(), done)
                    self.assertEqual(stat.S_IMODE(final.config.tasks.stat().st_mode), 0o640)
                    self.assertEqual(stat.S_IMODE(final.config.state.stat().st_mode), 0o600)
                    self.assertEqual(stat.S_IMODE(final.config.done.stat().st_mode), 0o600)
                    for key, value in preserved.items():
                        self.assertEqual(final.state.get(key), value)
                    self.assertIsNone(final.state['pending_planning'])
                    self.assertEqual(len(final.state['planning_events']), 1)
                    event = final.state['planning_events'][0]
                    if captured is not None:
                        self.assertEqual(event, captured)
                    self.assertEqual(event['changes'], {'01.02': {'before': None, 'after': 'unplanned', 'changed': True}})
                    self.assertFalse(event['completion_evidence'])
                    self.assertIsNone(event['head'])
                    self.assertIn('  Preserve indentation.  \r\n\r\nSecond line.  \r\n', final.catalogue_text)
                    check_project(final, generated=True, strict_evidence=True)

    def test_previews_have_no_clock_uuid_lock_or_schema_write(self):
        tracker = self.create(views=True)
        lock = self.root / '.task-state.lock'
        lock.unlink(missing_ok=True)
        before = managed(self.root)
        with mock.patch('queuetie.unplanned_creation.uuid.uuid4', side_effect=AssertionError('reserved UUID')), \
                mock.patch('queuetie.unplanned_creation.datetime') as clock, \
                forbid_providers():
            clock.now.side_effect = AssertionError('reserved timestamp')
            result = self.capture(dry_run=True)
        self.assertEqual(before, managed(self.root))
        self.assertFalse(lock.exists())
        self.assertIsNone(result.preview['planning']['operation_id'])
        self.assertIsNone(result.preview['planning']['recorded_at'])
        self.assertFalse(result.preview['completion_evidence'])
        self.assertTrue(result.preview['can_apply'])
        self.assertIn({'path': str(tracker.config.state.relative_to(tracker.config.root)), 'changed': True},
                      result.preview['files'])

    def test_pending_creation_blocks_other_add_preview_note_and_existing_transition(self):
        tracker = self.create()
        self.interrupt()
        from queuetie.disposition_operations import transition_tasks
        for call in (lambda: add_task(self.root, '02.01', title='Other'),
                     lambda: self.capture(dry_run=True),
                     lambda: note_task(self.root, '01.01', message='Unrelated'),
                     lambda: transition_tasks(self.root, ['01.01'], 'unplanned', reason='Different')):
            with self.subTest(call=call):
                error = self.assert_refused_unchanged(call)
                self.assertIn(error.code, ('recovery_pending', 'conflict'))
        change_state(self.root, 'sync')
        self.assertIsNone(Tracker(self.root).state['pending_planning'])
        self.assertEqual(len(Tracker(self.root).state['planning_events']), 1)

    def test_recomputed_receipt_hashes_cannot_edit_existing_prose(self):
        tracker = self.create()
        self.interrupt()
        def corrupt(receipt):
            old = tracker.catalogue_text
            from queuetie.lifecycle import _apply
            after = _apply(old, receipt['edits']).replace('Accepted parent', 'Forged parent')
            from queuetie.unplanned_creation import _edits
            receipt['edits'] = _edits(old, after)
            receipt['after_tasks'] = digest(after.encode('utf-8'))
            receipt['event']['source_context']['after_tasks'] = receipt['after_tasks']
        self.rewrite_receipt(tracker, corrupt)
        error = self.assert_refused_unchanged(lambda: change_state(self.root, 'sync'))
        self.assertIn('canonical localized add', str(error))
        self.assertNotIn('Forged parent', tracker.config.tasks.read_text())

    def test_changed_recipe_with_resigned_hashes_cannot_authorize_other_definition(self):
        tracker = self.create()
        self.interrupt()
        def corrupt(receipt):
            receipt['creation']['title'] = 'Different capture'
            receipt['event']['source_context']['creation']['title'] = 'Different capture'
        self.rewrite_receipt(tracker, corrupt)
        error = self.assert_refused_unchanged(lambda: change_state(self.root, 'sync'))
        self.assertIn('canonical localized add', str(error))

    def test_empty_list_parent_and_model_are_invalid_in_retained_and_pending_creation(self):
        for pending in (False, True):
            for field in ('parent', 'model_override'):
                with self.subTest(pending=pending, field=field), tempfile.TemporaryDirectory() as folder:
                    root = Path(folder)
                    tracker = self.create(root)
                    if pending:
                        self.interrupt(root)
                    else:
                        self.capture(root)
                    state = decode_state(tracker.config.state.read_bytes(), 'state')
                    if pending:
                        receipt = state['pending_planning']
                        receipt['creation'][field] = []
                        receipt['event']['source_context']['creation'][field] = []
                        receipt['intent_sha256'] = intent_digest(receipt)
                    else:
                        state['planning_events'][0]['source_context']['creation'][field] = []
                    error = self.assert_refused_unchanged(lambda: Tracker(
                        root, state=state, catalogue_text=tracker.config.tasks.read_bytes().decode('utf-8'),
                        _allow_pending_planning=pending), root)
                    self.assertEqual(error.code, 'invalid_data')

    def test_native_creation_text_limits_are_enforced_in_retained_and_pending_records(self):
        from queuetie.text_input import CAPTURE_DESCRIPTION_MAX_BYTES, CAPTURE_REASON_MAX_BYTES
        for pending in (False, True):
            for field, limit in (('description', CAPTURE_DESCRIPTION_MAX_BYTES),
                                 ('reason', CAPTURE_REASON_MAX_BYTES)):
                with self.subTest(pending=pending, field=field), tempfile.TemporaryDirectory() as folder:
                    root = Path(folder)
                    tracker = self.create(root)
                    if pending:
                        self.interrupt(root)
                    else:
                        self.capture(root)
                    state = decode_state(tracker.config.state.read_bytes(), 'state')
                    receipt = state['pending_planning'] if pending else None
                    event = receipt['event'] if pending else state['planning_events'][0]
                    over_limit = '雪' * (limit // len('雪'.encode('utf-8')) + 1)
                    if field == 'description':
                        event['source_context']['creation']['description'] = over_limit
                        if pending:
                            receipt['creation']['description'] = over_limit
                    else:
                        event['reason'] = event['source_context']['request']['reason'] = over_limit
                        if pending:
                            receipt['request']['reason'] = over_limit
                    if pending:
                        receipt['intent_sha256'] = intent_digest(receipt)
                    error = self.assert_refused_unchanged(lambda: Tracker(
                        root, state=state, catalogue_text=tracker.config.tasks.read_bytes().decode('utf-8'),
                        _allow_pending_planning=pending), root)
                    self.assertEqual(error.code, 'invalid_data')
                    self.assertIn('UTF-8 byte limit', str(error))

    def test_native_creation_rejects_fabricated_prior_cycle_and_downgraded_receipt(self):
        for corruption in ('cycle', 'downgrade', 'unknown_legacy_event', 'second_target'):
            with self.subTest(corruption=corruption), tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                tracker = self.create(root)
                self.interrupt(root)
                state = decode_state(tracker.config.state.read_bytes(), 'state')
                receipt = state['pending_planning']
                if corruption == 'cycle':
                    receipt['event']['cycle_context']['01.02']['lifecycle_count'] = 1
                    receipt['event']['source_context']['postconditions']['01.02']['lifecycle_count'] = 1
                elif corruption == 'downgrade':
                    receipt['schema'] = 1
                    del receipt['creation']
                elif corruption == 'unknown_legacy_event':
                    forged = deepcopy(receipt['event'])
                    forged['operation_id'] = 'f' * 32
                    state['planning_events'].append(forged)
                    from queuetie.disposition_state import state_digest
                    receipt['state_sha256'] = state_digest(state)
                else:
                    receipt['event']['targets'].append('01.03')
                receipt['intent_sha256'] = intent_digest(receipt)
                atomic_write(tracker.config.state, dumps_state(state))
                self.assert_refused_unchanged(lambda: change_state(root, 'sync'), root)

    def test_changed_captured_input_paths_and_state_are_preserved_for_repair(self):
        for field in ('tasks', 'done', 'todo', 'config_file', 'policy', 'state'):
            with self.subTest(field=field), tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                tracker = self.create(root)
                self.interrupt(root)
                path = getattr(tracker.config, field)
                if field == 'state':
                    state = decode_state(path.read_bytes(), 'state')
                    state['notes'][0]['message'] += ' changed'
                    atomic_write(path, dumps_state(state))
                else:
                    atomic_write(path, path.read_text() + '\n')
                self.assert_refused_unchanged(lambda: change_state(root, 'sync'), root)

    def test_views_finish_after_retained_event_without_repeating_creation(self):
        tracker = self.create(views=True)
        before_done = tracker.config.done.read_bytes()
        paths = self.interrupt(step=5)
        self.assertEqual(paths[-1], self.root.resolve() / 'Roadmap.md')
        committed = Tracker(self.root)
        event = deepcopy(committed.state['planning_events'][0])
        self.assertIsNone(committed.state['pending_planning'])
        self.assert_refused_unchanged(lambda: self.capture())
        with forbid_providers():
            change_state(self.root, 'sync')
        final = Tracker(self.root)
        self.assertEqual(final.state['planning_events'], [event])
        self.assertEqual(final.config.done.read_bytes(), before_done)
        self.assertIn('Unplanned review', (self.root / 'Roadmap.md').read_text())
        check_project(final, generated=True, strict_evidence=True)

    def test_creation_refuses_to_invent_history_for_other_legacy_off_plan_input(self):
        initialize(self.root)
        add_task(self.root, '02.01', title='Manually captured legacy row')
        store(self.root, 'unplanned', ident='02.01')
        for dry_run in (True, False):
            with self.subTest(dry_run=dry_run):
                error = self.assert_refused_unchanged(lambda: add_task(
                    self.root, '01.01', title='New capture', disposition='unplanned', dry_run=dry_run))
                self.assertIn('no recorded planning decision', str(error))
