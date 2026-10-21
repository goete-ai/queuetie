"""Lossless removal, dependency safety, retired identities, and crash recovery."""
from __future__ import annotations
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
from queuetie.catalogue import read_tasks
from queuetie.errors import TaskError
from queuetie.operations import add_task, done_task, edit_task, initialize, change_state
from queuetie.removal import remove_tasks
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker
from test_product import ProductCase, ROOT
from test_workflow import CatalogueCase, task


class RemovalTests(ProductCase):
    def test_single_removal_preserves_unrelated_bytes_crlf_unicode_fences_and_group_prose(self):
        self.setup_tasks()
        edit_task(self.root, '01.01', changes={'description': 'Café 雪\n\n```markdown\n<a id="todo-99-01"></a>\n```'})
        path = self.root / 'TASKS.md'
        text = path.read_text().replace('## 01 — Tasks', '## 01 — Tasks\n\nRetain this group introduction.')
        text += '\n<a id="endnotes"></a>\nKeep these external notes.\n'
        path.write_bytes(text.replace('\n', '\r\n').encode())
        before = Tracker(self.root)
        original = before.catalogue_text
        journal = (self.root / 'DONE.md').read_bytes()
        updated, report = remove_tasks(self.root, ['01.01'])
        self.assertEqual(report['removed'], ['01.01'])
        self.assertEqual(updated.tasks['01.02'].body, before.tasks['01.02'].body)
        span = original.index('<a id="todo-01-01"></a>')
        end = before.tasks['01.01'].end
        self.assertTrue(updated.catalogue_text.startswith(original[:span]))
        self.assertTrue(updated.catalogue_text.endswith(original[end:]))
        self.assertEqual(updated.state['removed']['01.01']['block'], original[span:end])
        self.assertIn('Café 雪', updated.status('01.01')['definition'])
        self.assertNotIn(b'\n', path.read_bytes().replace(b'\r\n', b''))
        self.assertEqual((self.root / 'DONE.md').read_bytes(), journal)
        self.cli('check', '--generated')

    def test_last_item_removal_retains_link_anchor_and_allows_empty_catalogue(self):
        initialize(self.root)
        add_task(self.root, '01.01', title='Only')
        self.cli('remove', '01.01')
        self.assertEqual(read_tasks(self.root / 'TASKS.md'), {})
        self.assertIn('<a id="todo-01-01"></a>', (self.root / 'TASKS.md').read_text())
        self.assertNotIn('- [ ] **01.01', (self.root / 'TASKS.md').read_text())
        self.assertEqual(self.cli('plan', '--id').stdout.strip(), 'no_task')
        add_task(self.root, '01.02', title='Fresh ID')
        self.assertEqual((self.root / 'TASKS.md').read_text().count('## 01 — Tasks'), 1)
        self.cli('check', '--generated')

    def test_empty_group_reused_before_later_group(self):
        self.setup_tasks()
        add_task(self.root, '02.01', title='Another group')
        remove_tasks(self.root, ['01.01', '01.02'])
        add_task(self.root, '01.03', title='Reuse section')
        tracker = Tracker(self.root)
        self.assertEqual(list(tracker.tasks), ['01.03', '02.01'])
        self.assertEqual(tracker.catalogue_text.count('## 01 — Tasks'), 1)

    def test_batch_removal_of_internal_dependencies_is_explicit_not_cascading(self):
        self.setup_tasks()
        edit_task(self.root, '01.02', changes={'requires': ['01.01']})
        add_task(self.root, '01.03', title='Unrelated')
        self.cli('remove', '01.01', '01.02')
        self.assertEqual(set(Tracker(self.root).tasks), {'01.03'})

    def test_requires_and_after_references_fail_without_partial_publication(self):
        self.setup_tasks()
        for kind in ('requires', 'after'):
            with self.subTest(kind=kind):
                edit_task(self.root, '01.02', changes={'requires': [], 'after': [], kind: ['01.01']})
                schema = Tracker(self.root).state['schema']
                before = self.files()
                error = self.cli('remove', '01.01', expected=2)
                self.assertIn('01.02 ' + kind + ' 01.01', error.stderr)
                self.assertEqual(before, self.files())
                self.assertEqual(Tracker(self.root).state['schema'], schema)

    def test_gate_group_expansion_cannot_be_silently_weakened(self):
        self.setup_tasks()
        add_task(self.root, 'G01.1', title='Gate one')
        add_task(self.root, 'G01.2', title='Final gate')
        add_task(self.root, '02.01', title='Consumer', requires=['G01'])
        before = self.files()
        self.cli('remove', 'G01.1', expected=2)
        self.assertEqual(before, self.files())
        self.cli('edit', '02.01', '--requires', 'G01.2')
        self.cli('remove', 'G01.1')
        self.assertNotIn('G01.1', Tracker(self.root).tasks)
        self.cli('check', '--generated')

    def test_implicit_gate_membership_recomputed_after_scope_removal(self):
        self.setup_tasks()
        add_task(self.root, 'G01.1', title='Integration')
        self.cli('remove', '01.02')
        self.assertEqual([r['task'] for r in Tracker(self.root).status('G01.1')['dependencies']], ['01.01'])

    def test_joint_unit_with_mutual_requires_can_be_removed_as_one_explicit_batch(self):
        self.setup_tasks()
        edit_task(self.root, '01.01', changes={'unit': 'pair'})
        edit_task(self.root, '01.02', changes={'unit': 'pair', 'requires': ['01.01']})
        edit_task(self.root, '01.01', changes={'requires': ['01.02']})
        self.cli('remove', '01.01', expected=2)
        self.cli('remove', '01.01', '01.02')
        self.assertEqual(Tracker(self.root).tasks, {})

    def test_unknown_malformed_duplicate_and_mixed_ids_are_all_or_nothing(self):
        self.setup_tasks()
        for ids in ((), ('99.99',), ('wat',), ('01.01', '99.99'), ('01.01', '01.01')):
            with self.subTest(ids=ids):
                before = self.files()
                self.cli('remove', *ids, expected=2)
                self.assertEqual(before, self.files())

    def test_api_rejects_string_in_place_of_id_sequence(self):
        self.setup_tasks()
        for value in ('01.01', None, 1):
            with self.subTest(value=value), self.assertRaisesRegex(TaskError, 'sequence'):
                remove_tasks(self.root, value)

    def test_completed_removal_requires_flag_and_preserves_done_bytes_and_mode(self):
        self.setup_tasks()
        self.cli('done', '01.01', '-m', 'Verified before retirement.')
        path = self.root / 'DONE.md'
        path.chmod(0o640)
        before = self.files()
        self.cli('remove', '01.01', expected=2)
        self.assertEqual(before, self.files())
        self.cli('remove', '01.01', '--allow-done')
        self.assertEqual(self.files()['DONE.md'], before['DONE.md'])
        self.assertEqual(path.stat().st_mode & 0o777, 0o640)
        self.assertTrue(Tracker(self.root).status('01.01')['complete'])

    def test_pending_item_with_existing_handwritten_journal_notes_can_be_removed(self):
        self.setup_tasks()
        journal = self.root / 'DONE.md'
        journal.write_text('# Notes\n\n## 01.01 — Old work\n\nHandwritten history.\n')
        before = journal.read_bytes()
        remove_tasks(self.root, ['01.01'])
        self.assertEqual(journal.read_bytes(), before)

    def test_selected_item_clears_current_but_preserves_entire_selection_history(self):
        self.setup_tasks()
        change_state(self.root, 'select', ident='01.01')
        selections = Tracker(self.root).state['selections']
        tracker, report = remove_tasks(self.root, ['01.01'])
        self.assertTrue(report['cleared_current'])
        self.assertIsNone(tracker.active())
        self.assertEqual(tracker.state['selections'], selections)
        self.assertEqual(tracker.status('01.01')['selections'], selections)
        self.cli('check', '--generated')

    def test_other_active_selection_is_not_cleared(self):
        self.setup_tasks()
        change_state(self.root, 'select', ident='01.01')
        before = Tracker(self.root).state['current']
        tracker, report = remove_tasks(self.root, ['01.02'])
        self.assertFalse(report['cleared_current'])
        self.assertEqual(tracker.state['current'], before)

    def test_dry_run_preserves_every_file_byte_and_mtime_and_does_not_retire_id(self):
        self.setup_tasks()
        change_state(self.root, 'select', ident='01.01')
        schema = Tracker(self.root).state['schema']
        before = self.files()
        result = json.loads(self.cli('remove', '01.01', '--dry-run', '--json').stdout)['data']
        self.assertTrue(result['dry_run'])
        self.assertTrue(result['cleared_current'])
        self.assertEqual(result['removed'], ['01.01'])
        self.assertEqual(before, self.files())
        self.assertEqual(Tracker(self.root).state['schema'], schema)

    def test_removed_id_is_reserved_and_retries_are_byte_and_mtime_idempotent(self):
        self.setup_tasks()
        self.cli('remove', '01.01')
        before = self.files()
        self.cli('remove', '01.01')
        self.cli('add', '01.01', '--title', 'Cannot recycle', expected=2)
        self.assertEqual(before, self.files())
        status = json.loads(self.cli('status', '01.01', '--json').stdout)['data']
        self.assertEqual(status['status'], 'removed')
        self.assertEqual(status['title'], 'First')
        self.assertIn('Status: removed', self.cli('status', '01.01').stdout)
        self.assertIn('First acceptance criteria.', self.cli('status', '01.01', '--context').stdout)
        self.assertEqual(before, self.files())
        self.assertEqual(json.loads(self.cli('status', '--json').stdout)['data']['removed'], 1)

    def test_mixed_already_retired_and_live_items(self):
        self.setup_tasks()
        remove_tasks(self.root, ['01.01'])
        tracker, report = remove_tasks(self.root, ['01.01', '01.02'])
        self.assertEqual(report['already_removed'], ['01.01'])
        self.assertEqual(report['removed'], ['01.02'])
        self.assertEqual(tracker.tasks, {})

    def test_adoption_of_schema_three_is_idempotent_without_resetting_archive(self):
        self.setup_tasks()
        remove_tasks(self.root, ['01.01'])
        before = self.files()
        initialize(self.root)
        self.assertEqual(before, self.files())

    def test_removal_uses_configured_nested_paths(self):
        initialize(self.root, paths={'tasks': 'planning/ALL.md', 'todo': 'planning/OPEN.md',
                                     'state': '.queuetie/state.json', 'done': 'notes/HISTORY.md'})
        add_task(self.root, '01.01', title='Custom paths')
        done = (self.root / 'notes/HISTORY.md').read_bytes()
        self.cli('remove', '01.01')
        tracker = Tracker(self.root)
        self.assertEqual(tracker.tasks, {})
        self.assertGreaterEqual(tracker.state['schema'], 5)  # 11 with scope history (38.02)
        self.assertFalse((self.root / 'TASKS.md').exists())
        self.assertEqual((self.root / 'notes/HISTORY.md').read_bytes(), done)
        self.cli('check', '--generated')

    def test_removal_of_optional_item_is_curation_not_optional_work_selection(self):
        initialize(self.root, optional_groups=['13'])
        add_task(self.root, '13.01', title='Optional')
        self.cli('remove', '13.01')
        self.assertEqual(Tracker(self.root).tasks, {})

    def test_reintroduced_retired_id_fails_without_accepting_new_work_under_old_evidence(self):
        self.setup_tasks()
        tracker, _ = remove_tasks(self.root, ['01.01'])
        path = self.root / 'TASKS.md'
        path.write_text(path.read_text() + tracker.state['removed']['01.01']['block'])
        before = self.files()
        self.cli('check', expected=2)
        self.assertEqual(before, self.files())

    def test_malformed_archive_and_pending_receipt_fail_without_tracebacks_or_writes(self):
        self.setup_tasks()
        tracker, _ = remove_tasks(self.root, ['01.01'])
        original = deepcopy(tracker.state)
        changes = [lambda s: s['removed'].update({'bad': s['removed'].pop('01.01')}),
                   lambda s: s['removed']['01.01'].update(block='not a task'),
                   lambda s: s['removed']['01.01'].update(title=42),
                   lambda s: s['removed']['01.01'].update(complete='true'),
                   lambda s: s.update(pending_removal=[]),
                   lambda s: s.update(pending_removal={'tasks': [], 'before_sha256': 'x', 'after_sha256': 'y'}),
                   lambda s: s.update(current={'task': '01.01', 'reason': '', 'at_commit': None})]
        for change in changes:
            with self.subTest(change=change):
                state = deepcopy(original)
                change(state)
                (self.root / 'task-state.json').write_text(json.dumps(state))
                before = self.files()
                self.cli('check', expected=2)
                self.cli('sync', expected=2)
                self.assertEqual(before, self.files())

    def test_retired_anchor_without_archive_cannot_be_reused(self):
        self.setup_tasks()
        remove_tasks(self.root, ['01.01'])
        # Even accidental loss of the archive must not allow duplicate anchors.
        state = Tracker(self.root).state
        state['removed'] = {}
        (self.root / 'task-state.json').write_text(json.dumps(state))
        self.cli('add', '01.01', '--title', 'Do not reuse retained anchor', expected=2)

    def test_allow_done_is_not_a_force_flag_for_references(self):
        self.setup_tasks()
        done_task(self.root, '01.01', message='Complete prerequisite.')
        edit_task(self.root, '01.02', changes={'requires': ['01.01']})
        before = self.files()
        self.cli('remove', '01.01', '--allow-done', expected=2)
        self.assertEqual(before, self.files())

    def test_new_final_gate_cannot_inherit_false_completed_status(self):
        initialize(self.root)
        add_task(self.root, 'G01.1', title='Earlier gate')
        add_task(self.root, 'G01.2', title='Middle gate')
        add_task(self.root, 'G01.3', title='Final gate')
        done_task(self.root, 'G01.2', message='Middle gate only.')
        before = self.files()
        error = self.cli('remove', 'G01.3', expected=2)
        self.assertIn('completed gate has unfinished members', error.stderr)
        self.assertEqual(before, self.files())



class RemovalRecoveryTests(ProductCase):
    def interrupt(self, boundary=2, *, after=False):
        counter = 0
        def writer(path, text):
            nonlocal counter
            counter += 1
            if counter == boundary and not after:
                raise OSError('injected removal boundary')
            atomic_write(path, text)
            if counter == boundary and after:
                raise OSError('injected removal boundary')
        with mock.patch('queuetie.operations.atomic_write', side_effect=writer):
            with self.assertRaisesRegex(OSError, 'injected'):
                remove_tasks(self.root, ['01.01'])

    def test_each_publication_boundary_before_and_after_replace_recovers_by_retry_or_sync(self):
        for recover in ('retry', 'sync'):
            for after in (False, True):
                for boundary in range(1, 5):
                    with self.subTest(recover=recover, after=after, boundary=boundary):
                        with tempfile.TemporaryDirectory() as directory:
                            root = Path(directory)
                            initialize(root)
                            add_task(root, '01.01', title='Remove safely')
                            add_task(root, '01.02', title='Retain')
                            change_state(root, 'select', ident='01.01')
                            real = self.root
                            self.root = root
                            try:
                                selections = Tracker(root).state['selections']
                                self.interrupt(boundary, after=after)
                                # Before the first replace no intent was persisted.
                                if recover == 'retry' or boundary == 1 and not after:
                                    remove_tasks(root, ['01.01'])
                                else:
                                    change_state(root, 'sync')
                                tracker = Tracker(root)
                                self.assertEqual(set(tracker.tasks), {'01.02'})
                                self.assertIsNone(tracker.state['pending_removal'])
                                self.assertIsNone(tracker.state['current'])
                                self.assertEqual(tracker.state['selections'], selections)
                                self.assertEqual((root / 'TODO.md').read_text(), tracker.markdown())
                            finally:
                                self.root = real

    def test_pending_removal_reads_and_unrelated_mutations_refuse_without_writes(self):
        self.setup_tasks()
        self.interrupt()
        for args in [('status',), ('check',), ('plan',), ('edit', '01.02', '--title', 'Do not write'),
                     ('add', '01.03', '--title', 'Do not write'), ('done', '01.02', '--no-message'),
                     ('remove', '01.02'), ('remove', '01.01', '99.99'), ('remove', '01.01', '--dry-run')]:
            with self.subTest(args=args):
                before = self.files()
                self.cli(*args, expected=2)
                self.assertEqual(before, self.files())
        self.cli('sync')
        self.cli('check', '--generated')

    def test_recovery_refuses_changed_catalogue_without_overwriting_editor_work(self):
        self.setup_tasks()
        self.interrupt()
        path = self.root / 'TASKS.md'
        original = path.read_bytes()
        path.write_bytes(original + b'\nEditor note after interruption.\n')
        before = self.files()
        error = self.cli('sync', expected=2)
        self.assertIn('catalogue changed', error.stderr)
        self.assertEqual(before, self.files())
        path.write_bytes(original)
        self.cli('sync', '--next', '1')
        self.cli('check', '--generated', '--next', '1')

    def test_recovery_refuses_changed_archived_definition(self):
        self.setup_tasks()
        self.interrupt()
        path = self.root / 'task-state.json'
        state = json.loads(path.read_text())
        state['removed']['01.01']['block'] = state['removed']['01.01']['block'].replace('First acceptance', 'Changed acceptance')
        path.write_text(json.dumps(state))
        before = self.files()
        self.cli('sync', expected=2)
        self.assertEqual(before, self.files())

    def test_edit_detected_during_preflight_prevents_all_publication(self):
        self.setup_tasks()
        before = self.files()
        normal = Tracker.markdown
        def external_edit(tracker, count=10):
            (self.root / 'DONE.md').write_text('Concurrent note; preserve it.')
            return normal(tracker, count)
        with mock.patch.object(Tracker, 'markdown', external_edit):
            with self.assertRaisesRegex(TaskError, 'changed'):
                remove_tasks(self.root, ['01.01'])
        self.assertEqual(self.files()['TASKS.md'], before['TASKS.md'])
        self.assertEqual(self.files()['task-state.json'], before['task-state.json'])
        self.assertEqual((self.root / 'DONE.md').read_text(), 'Concurrent note; preserve it.')

    def test_concurrent_independent_removals_keep_every_archive(self):
        initialize(self.root)
        ids = [f'01.{n:02}' for n in range(1, 5)]
        for ident in ids:
            add_task(self.root, ident, title='Concurrent ' + ident)
        commands = [[sys.executable, '-m', 'queuetie', '--root', str(self.root), 'remove', ident] for ident in ids]
        processes = [subprocess.Popen(c, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for c in commands]
        try:
            for process in processes:
                out, err = process.communicate(timeout=60)
                self.assertEqual(process.returncode, 0, out + err)
        finally:
            for process in processes:
                if process.poll() is None:
                    process.kill()
                process.communicate()
        tracker = Tracker(self.root)
        self.assertEqual(tracker.tasks, {})
        self.assertEqual(set(tracker.state['removed']), set(ids))
        self.assertEqual((self.root / 'TODO.md').read_text(), tracker.markdown())

    def test_concurrent_adds_and_removal_do_not_lose_each_others_definitions(self):
        self.setup_tasks()
        args = [('add', '01.03', '--title', 'Third'), ('add', '01.04', '--title', 'Fourth'),
                ('remove', '01.02')]
        processes = [subprocess.Popen([sys.executable, '-m', 'queuetie', '--root', str(self.root), *a],
                                      stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for a in args]
        try:
            for process in processes:
                out, err = process.communicate(timeout=60)
                self.assertEqual(process.returncode, 0, out + err)
        finally:
            for process in processes:
                if process.poll() is None:
                    process.kill()
                process.communicate()
        tracker = Tracker(self.root)
        self.assertEqual(set(tracker.tasks), {'01.01', '01.03', '01.04'})
        self.assertEqual(set(tracker.state['removed']), {'01.02'})
        self.assertEqual((self.root / 'TODO.md').read_text(), tracker.markdown())


class RemovalHistoryTests(CatalogueCase):
    def test_deferral_and_renewal_history_archived_without_aging_or_affecting_other_records(self):
        self.catalogue(task('06.01'), task('06.02'))
        change_state(self.root, 'defer', ident='06.01', reason='Original', interval=5)
        change_state(self.root, 'defer', ident='06.01', reason='Renewed', interval=7)
        change_state(self.root, 'defer', ident='06.02', reason='Other', interval=5)
        before = self.tracker()
        updated, _ = remove_tasks(self.root, ['06.01'])
        self.assertEqual(updated.state['removed']['06.01']['deferral'], before.state['deferrals']['06.01'])
        self.assertEqual(updated.state['deferrals'], {'06.02': before.state['deferrals']['06.02']})
        self.assertEqual(updated.head, before.head)
        self.assertEqual(updated.deferral('06.02')['remaining_commits'], 5)
        self.assertEqual(updated.state['removed']['06.01']['at_commit'], before.head)

    def test_no_done_file_is_created_by_removing_a_pending_item(self):
        self.catalogue(task('06.01'))
        # The shared fixture now includes a journal for evidence-aware checks.
        # This case deliberately starts without one: removal must not create it.
        (self.root / 'DONE.md').unlink()
        self.assertFalse((self.root / 'DONE.md').exists())
        remove_tasks(self.root, ['06.01'])
        self.assertFalse((self.root / 'DONE.md').exists())

    def test_preview_does_not_create_a_writer_lock_in_an_adoptable_project(self):
        self.catalogue(task('06.01'))
        before = self.snapshot()
        self.assertFalse((self.root / '.task-state.lock').exists())
        remove_tasks(self.root, ['06.01'], dry_run=True)
        self.assertEqual(self.snapshot(), before)
        self.assertFalse((self.root / '.task-state.lock').exists())
