"""24.02: capture, archive, history and existing recovery retain disposition."""
from __future__ import annotations
from copy import deepcopy
import json
from pathlib import Path
import tempfile
from unittest import mock

from queuetie.catalogue import read_tasks
from queuetie.errors import TaskError
from queuetie.lifecycle import reopen_task, restore_task
from queuetie.notes import note_task
from queuetie.operations import change_state, done_task, edit_task
from queuetie.removal import remove_tasks, _span
from queuetie.snapshots import capture_project
from queuetie.storage import atomic_write, decode_json
from queuetie.tracker import Tracker
from queuetie.validation import check_project
from disposition_storage_support import PAIR, create, managed, store, forbid_providers
from test_product import ProductCase


class DispositionLifecycleTests(ProductCase):
    def test_remove_restore_exact_unplanned_and_rejected_blocks_without_providers(self):
        for value in ('unplanned', 'rejected'):
            with self.subTest(value=value), tempfile.TemporaryDirectory() as directory, forbid_providers():
                root = Path(directory)
                before = create(root, value=value, custom=True, crlf=True)
                start, end = _span(before, '01.01')
                expected = before.catalogue_text[start:end]
                removed, _ = remove_tasks(root, ['idea'])
                archive = removed.state['removed']['01.01']
                self.assertEqual(archive['block'], expected)
                self.assertNotIn('disposition', archive)  # block, not a second authority
                self.assertEqual(removed._archived_tasks['01.01'].disposition, value)
                self.assertEqual(removed.status('idea')['disposition'], value)
                self.assertEqual(removed.status('idea')['status'], 'removed')
                self.assertFalse(removed.status('idea')['selectable'])
                self.assertEqual(removed.state['lifecycle'][-1]['archives']['01.01'], archive)
                restored, _ = restore_task(root, 'idea', reason='Restore captured definition')
                self.assertEqual(restored.catalogue_text, before.catalogue_text)
                self.assertEqual(restored.tasks['01.01'].disposition, value)
                self.assertEqual(restored.tasks['01.01'].metadata, before.tasks['01.01'].metadata)
                self.assertEqual(restored.config.done.read_bytes(), before.file_bytes('done'))
                self.assertEqual(restored.config.tasks.stat().st_mode & 0o777, 0o640)
                check_project(Tracker(root), generated=True)

    def test_progress_notes_and_completion_cycle_evidence_are_never_rewritten(self):
        with forbid_providers():
            create(self.root, value=None, crlf=True)
            note_task(self.root, 'idea', message='Observation café, not completion evidence.')
            for cycle in range(2):
                done_task(self.root, 'idea', message=f'Existing evidence cycle {cycle}.')
                reopen_task(self.root, 'idea', reason='Explicitly reopen for review')
            store(self.root, 'unplanned')
            before = Tracker(self.root)
            ledger = deepcopy(before.state['completions'])
            notes = deepcopy(before.state['notes'])
            old_events = deepcopy(before.state['lifecycle'])
            journal = before.file_bytes('done')
            remove_tasks(self.root, ['idea'])
            restored, _ = restore_task(self.root, 'idea')
            self.assertEqual(restored.tasks['01.01'].disposition, 'unplanned')
            self.assertEqual(restored.state['completions'], ledger)
            self.assertEqual(restored.state['notes'], notes)
            self.assertEqual(restored.state['lifecycle'][:len(old_events)], old_events)
            self.assertEqual(restored.config.done.read_bytes(), journal)
            self.assertEqual(restored.config.done.stat().st_mode & 0o777, 0o600)
            self.assertEqual(restored.tasks['01.01'].model_override, PAIR)
            self.assertFalse(restored.tasks['01.01'].done)
            check_project(Tracker(self.root), generated=True, strict_evidence=True)

    def test_history_uses_each_retirement_capture_not_current_definition(self):
        create(self.root, value=None)
        for value in (None, 'unplanned', 'rejected'):
            store(self.root, value)
            remove_tasks(self.root, ['idea'])
            restore_task(self.root, 'idea')
        store(self.root, 'planned')
        change_state(self.root, 'sync')
        before = managed(self.root)
        history = Tracker(self.root).status('idea', history=True)
        self.assertEqual(history['disposition'], 'planned')
        captures = [row for row in history['history'] if row['operation']=='remove']
        self.assertEqual([row['disposition'] for row in captures], ['planned','unplanned','rejected'])
        for row in captures:
            task = read_tasks(self.root/'TASKS.md', text=row['archived_definition'])['01.01']
            self.assertEqual(row['disposition'], task.disposition)
            self.assertEqual(row['model_override'], PAIR)
        self.assertEqual(managed(self.root), before)

    def test_legacy_definition_defaults_planned_even_after_live_value_changes(self):
        create(self.root, value=None)
        remove_tasks(self.root, ['idea'])
        restore_task(self.root, 'idea')
        store(self.root, 'rejected')
        history = Tracker(self.root).status('idea', history=True)
        self.assertEqual(history['disposition'], 'rejected')
        old, = [row for row in history['history'] if row['operation']=='remove']
        self.assertNotIn('"disposition"', old['archived_definition'])
        self.assertEqual(old['disposition'], 'planned')

    def test_non_definition_evidence_does_not_acquire_invented_historical_values(self):
        create(self.root, value=None)
        note_task(self.root, 'idea', message='Actual observation')
        done_task(self.root, 'idea', message='Actual prior evidence')
        reopen_task(self.root, 'idea', reason='Review again')
        store(self.root, 'unplanned')
        tracker = Tracker(self.root)
        for event in tracker.status('idea', history=True)['history']:
            self.assertNotIn('disposition', event)
        self.assertEqual(tracker.status('idea', history=True)['disposition'], 'unplanned')

    def test_old_schema_three_archives_default_or_report_captured_value_without_upgrade(self):
        for value in (None, 'unplanned', 'rejected'):
            with self.subTest(value=value), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                create(root, value=value)
                removed, _ = remove_tasks(root, ['idea'])
                state = deepcopy(removed.state)
                for key in ('lifecycle','pending_lifecycle','completions','pending_completion'):
                    state.pop(key)
                state['schema'] = 3
                atomic_write(removed.config.state, json.dumps(state)+'\n')
                before = managed(root)
                tracker = Tracker(root)
                result = tracker.status('idea', history=True)
                row, = result['history']
                self.assertEqual(result['disposition'], value or 'planned')
                self.assertEqual(row['disposition'], value or 'planned')
                self.assertEqual(row['source'], 'archive')
                self.assertIsNone(row['operation_id'])
                self.assertEqual(tracker.state['schema'], 3)
                self.assertEqual(managed(root), before)

    def test_project_snapshot_captures_live_and_archived_values_not_later_disk(self):
        create(self.root, value='unplanned')
        store(self.root, 'rejected', ident='01.02')
        remove_tasks(self.root, ['01.02'])
        snapshot = capture_project(self.root)
        original = deepcopy(snapshot.files)
        store(self.root, 'planned')
        restore_task(self.root, '01.02')
        store(self.root, 'planned', ident='01.02')
        with mock.patch('queuetie.tracker.git_head', side_effect=AssertionError('new HEAD read')):
            historical = Tracker(self.root, config=snapshot.config, policy=snapshot.policy,
                state=decode_json(snapshot.files[snapshot.config.state], 'snapshot state'),
                catalogue_text=snapshot.files[snapshot.config.tasks].decode('utf-8'),
                _head=snapshot.head, _today=snapshot.today)
        self.assertEqual(historical.status('idea')['disposition'], 'unplanned')
        self.assertEqual(historical.status('01.02')['disposition'], 'rejected')
        self.assertEqual(historical.status('01.02')['status'], 'removed')
        self.assertEqual(snapshot.files, original)
        self.assertEqual(Tracker(self.root).status('idea')['disposition'], 'planned')

    def test_detached_status_inventory_history_and_preview_do_not_modify_sources(self):
        create(self.root)
        remove_tasks(self.root, ['idea'])
        tracker = Tracker(self.root)
        before = managed(self.root)
        state = deepcopy(tracker.state)
        for row in (tracker.status('idea'), tracker.inventory(states=['removed'])['items'][0]):
            row['disposition'] = 'rejected'
            row['metadata']['disposition'] = 'rejected'
            row['metadata']['model_override']['spec'] = 'altered'
        history = tracker.status('idea', history=True)
        history['history'][0]['disposition'] = 'planned'
        history['history'][0]['model_override']['spec'] = 'altered'
        _, preview = restore_task(self.root, 'idea', dry_run=True)
        self.assertNotIn('disposition', preview['fields'].get('01.01', {}))
        preview['fields']['01.01']['state']['after'] = 'altered'
        self.assertEqual(tracker.state, state)
        self.assertEqual(tracker.status('idea')['disposition'], 'unplanned')
        self.assertEqual(tracker.status('idea')['model_override'], PAIR)
        self.assertEqual(managed(self.root), before)

    def test_corrupted_archived_or_historical_disposition_rejected_without_publication(self):
        create(self.root)
        removed, _ = remove_tasks(self.root, ['idea'])
        path = removed.config.state
        base = deepcopy(removed.state)
        for where in ('archive','history','both'):
            state = deepcopy(base)
            entries = []
            if where in ('archive','both'): entries.append(state['removed']['01.01'])
            if where in ('history','both'): entries.append(state['lifecycle'][-1]['archives']['01.01'])
            for entry in entries:
                entry['block'] = entry['block'].replace('"unplanned"', '"not-native"')
            atomic_write(path, json.dumps(state)+'\n')
            before = managed(self.root)
            for fn in (lambda: Tracker(self.root), lambda: restore_task(self.root,'idea'),
                       lambda: change_state(self.root,'sync')):
                with self.subTest(where=where), self.assertRaises(TaskError): fn()
                self.assertEqual(managed(self.root), before)

    def test_outer_archive_value_cannot_override_the_block_authority(self):
        create(self.root)
        removed, _ = remove_tasks(self.root, ['idea'])
        state = deepcopy(removed.state)
        state['removed']['01.01']['disposition'] = 'planned'
        with self.assertRaisesRegex(TaskError, 'archive fields'):
            Tracker(self.root, state=state, catalogue_text=removed.catalogue_text)

    def test_legacy_completed_archive_round_trip_retains_evidence_and_default(self):
        create(self.root, value=None)
        done_task(self.root, 'idea', message='Retain original completion identity')
        before = Tracker(self.root)
        remove_tasks(self.root, ['idea'], allow_done=True)
        restored, _ = restore_task(self.root, 'idea')
        self.assertEqual(restored.catalogue_text, before.catalogue_text)
        self.assertTrue(restored.tasks['01.01'].done)
        self.assertEqual(restored.status('idea')['disposition'], 'planned')
        self.assertEqual(restored.state['completions'], before.state['completions'])
        self.assertEqual(restored.config.done.read_bytes(), before.file_bytes('done'))

    def test_removal_and_restore_recovery_preserve_disposition_at_all_publication_boundaries(self):
        for operation in ('remove', 'restore'):
            for step in range(1,5):
                for after_write in (False, True):
                    with self.subTest(operation=operation,step=step,after=after_write), tempfile.TemporaryDirectory() as directory:
                        root = Path(directory)
                        original = create(root, value='rejected', custom=True, crlf=True)
                        if operation=='restore': remove_tasks(root,['idea'])
                        count = 0
                        def writer(path,text):
                            nonlocal count
                            count += 1
                            if count==step and not after_write: raise OSError('injected disposition interruption')
                            atomic_write(path,text)
                            if count==step and after_write: raise OSError('injected disposition interruption')
                        def invoke():
                            return remove_tasks(root,['idea']) if operation=='remove' else restore_task(root,'idea')
                        with forbid_providers(), mock.patch('queuetie.operations.atomic_write',side_effect=writer):
                            with self.assertRaisesRegex(OSError,'injected disposition'): invoke()
                        self.assertEqual(count,step)
                        with forbid_providers():
                            recovered, _ = invoke()
                            if operation=='remove': recovered, _ = restore_task(root,'idea')
                        self.assertEqual(recovered.catalogue_text,original.catalogue_text)
                        self.assertEqual(recovered.tasks['01.01'].disposition,'rejected')
                        self.assertEqual(recovered.tasks['01.01'].model_override,PAIR)
                        self.assertEqual(recovered.config.done.read_bytes(),original.file_bytes('done'))
                        self.assertEqual(recovered.config.tasks.stat().st_mode&0o777,0o640)
                        check_project(Tracker(root),generated=True)

    def test_valid_disposition_tampering_cannot_bypass_pending_archive_hash(self):
        create(self.root,value='unplanned')
        real = atomic_write
        count = 0
        def writer(path,text):
            nonlocal count
            count += 1
            if count==2: raise OSError('stop before TASKS publication')
            real(path,text)
        with mock.patch('queuetie.operations.atomic_write',side_effect=writer):
            with self.assertRaises(OSError): remove_tasks(self.root,['idea'])
        path=self.root/'task-state.json'
        state=json.loads(path.read_text())
        for entry in (state['removed']['01.01'],state['lifecycle'][-1]['archives']['01.01']):
            entry['block']=entry['block'].replace('"unplanned"','"rejected"')
        atomic_write(path,json.dumps(state)+'\n')
        before=managed(self.root)
        with self.assertRaises(TaskError): change_state(self.root,'sync')
        self.assertEqual(managed(self.root),before)
