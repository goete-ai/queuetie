"""Whole-request, explicit-set editing: graph validity, publication and CLI safety."""
from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from queuetie.cli import COMMANDS, main
from queuetie.errors import TaskError
from queuetie.lifecycle import reopen_task, restore_task
from queuetie.notes import note_task
from queuetie.operations import initialize, add_task, edit_task, done_task, change_state
from queuetie.removal import remove_tasks
from queuetie.sequence_ops import change_sequence
from queuetie.shell_completion import suggest
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker

SOURCE = Path(__file__).resolve().parents[1]


class BatchEditTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='queuetie batch ')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        initialize(self.root)
        for i in range(1, 4):
            add_task(self.root, f'01.{i:02}', title=f'Original {i}', description=f'Preserve definition {i}.')

    def files(self, root=None):
        root = root or self.root
        return {str(p.relative_to(root)): (p.read_bytes(), p.stat().st_mtime_ns, p.stat().st_mode)
                for p in root.rglob('*') if p.is_file() and p.name != '.task-state.lock'}

    def cli(self, *args, expected=0):
        with redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err:
            try:
                result = main(['--root', str(self.root), *args])
            except SystemExit as error:
                result = error.code
        self.assertEqual(result, expected, out.getvalue() + err.getvalue())
        self.assertNotIn('Traceback', err.getvalue())
        return out.getvalue(), err.getvalue()

    def test_shared_fields_have_explicit_per_item_json_results(self):
        before = self.files()
        untouched = Tracker(self.root).tasks['01.03'].body
        out, err = self.cli('edit', '01.02', '--also', '01.01', '--title', 'Shared café',
                            '--priority', '3', '--description', 'Same criteria for both.\n', '--json')
        result = json.loads(out)
        self.assertEqual(result['schema_version'], 1)
        self.assertTrue(result['ok'])
        self.assertEqual(result['data']['tasks'], ['01.02', '01.01'])
        self.assertEqual([r['task'] for r in result['data']['items']], ['01.02', '01.01'])
        for row in result['data']['items']:
            self.assertEqual((row['title'], row['priority'], row['description']),
                             ('Shared café', 3, 'Same criteria for both.'))
        self.assertEqual(err, '')
        tracker = Tracker(self.root)
        self.assertEqual(tracker.tasks['01.03'].body, untouched)
        self.assertEqual(tracker.tasks['01.03'].title, 'Original 3')
        self.assertEqual({k for k in before if before[k] != self.files()[k]}, {'TASKS.md', 'TODO.md'})
        self.cli('check', '--generated', '--strict-evidence')

    def test_single_result_shape_remains_item_status_and_human_batch_names_all(self):
        out, _ = self.cli('edit', '01.01', '--priority', '4', '--json')
        self.assertEqual(json.loads(out)['data']['task'], '01.01')
        self.assertNotIn('items', json.loads(out)['data'])
        out, _ = self.cli('edit', '01.01', '--also', '01.03', '--priority', '7')
        self.assertIn('01.01, 01.03', out)
        self.assertIn('complete set', out)
        # 22, claim, renew, release, takeover (36.02), baseline (38.03), revision and watch (45.01), read (01.16),
        # apply (48.02): bulk request files, not wildcard or query batches; rename (47.04), reorder (47.06)
        self.assertEqual(len(COMMANDS), 33)
        self.assertIn('prerequisites', COMMANDS)
        self.assertIn('disposition', COMMANDS)
        self.assertNotIn('batch', COMMANDS)

    def test_preview_lists_all_requested_effects_without_writes_or_lock_creation(self):
        (self.root / '.task-state.lock').unlink()
        before = self.files()
        directory_mtime = self.root.stat().st_mtime_ns
        with mock.patch('queuetie.operations.state_lock') as lock, mock.patch('queuetie.operations._publish') as publish:
            preview = edit_task(self.root, '01.01', also=['01.02'], changes={'priority': 5}, dry_run=True).preview
            lock.assert_not_called()
            publish.assert_not_called()
        self.assertEqual(preview['tasks'], ['01.01', '01.02'])
        self.assertEqual(set(preview['fields']), {'01.01', '01.02'})
        self.assertEqual([r['path'] for r in preview['files']], ['TASKS.md', 'TODO.md'])
        self.assertTrue(preview['revalidate_on_apply'])
        self.assertFalse(preview['event_identity_reserved'])
        self.assertEqual(before, self.files())
        self.assertEqual(directory_mtime, self.root.stat().st_mtime_ns)
        self.assertFalse((self.root / '.task-state.lock').exists())
        edit_task(self.root, '01.01', also=['01.02'], changes={'priority': 5})
        for ident in preview['fields']:
            self.assertEqual(Tracker(self.root).tasks[ident].metadata['priority'], 5)

    def test_repeated_flag_accumulates_and_duplicate_targets_fail_before_access(self):
        self.cli('edit', '01.01', '--also', '01.02', '--also', '01.03', '--priority', '9')
        self.assertTrue(all(t.metadata['priority'] == 9 for t in Tracker(self.root).tasks.values()))
        for others in [('01.01',), ('01.02', '01.02')]:
            before = self.files()
            with mock.patch('queuetie.cli.discover_root') as discovery, mock.patch('queuetie.text_input.acquire_text') as read:
                _, err = self.cli('edit', '01.01', '--also', *others, '--priority', '2', '--json', expected=2)
                discovery.assert_not_called()
                read.assert_not_called()
            self.assertEqual(json.loads(err)['error']['code'], 'invalid_arguments')
            self.assertEqual(before, self.files())
        self.cli('edit', '01.01', '--also', '01.02', '--also', '01.02', '--priority', '2', expected=2)

    def test_api_rejects_malformed_target_sets_before_lock_and_text_input(self):
        for others in [None, '01.02', b'01.02', {'01.02': 1}, {'01.02'}, ['01.01'], ['*'], [None], [1]]:
            with self.subTest(others=others), mock.patch('queuetie.operations.state_lock') as lock, mock.patch('queuetie.text_input.acquire_text') as read:
                with self.assertRaises(TaskError):
                    edit_task(self.root, '01.01', also=others, changes={'priority': 3})
                lock.assert_not_called()
                read.assert_not_called()

    def test_unknown_member_rejects_entire_set_in_either_order(self):
        before = self.files()
        for ids in [('01.01', '99.99'), ('99.99', '01.01')]:
            for dry_run in (True, False):
                with self.subTest(ids=ids, dry_run=dry_run):
                    with self.assertRaises(TaskError) as error:
                        edit_task(self.root, ids[0], also=ids[1:], changes={'priority': 0}, dry_run=dry_run)
                    self.assertEqual(error.exception.code, 'unknown_identity')
                    self.assertEqual(error.exception.details['tasks'], ['99.99'])
                    self.assertEqual(before, self.files())

    def test_removed_member_is_not_skipped_or_restored(self):
        remove_tasks(self.root, ['01.02'])
        before = self.files()
        for dry_run in (True, False):
            with self.assertRaises(TaskError) as error:
                edit_task(self.root, '01.01', also=['01.02'], changes={'priority': 0}, dry_run=dry_run)
            self.assertEqual(error.exception.code, 'conflict')
            self.assertEqual(before, self.files())
        restore_task(self.root, '01.02')
        edit_task(self.root, '01.01', also=['01.02'], changes={'priority': 0})
        self.assertEqual(Tracker(self.root).tasks['01.02'].metadata['priority'], 0)

    def test_shared_dependency_fields_and_clear_do_not_cascade(self):
        preview = edit_task(self.root, '01.01', also=['01.02'], changes={'requires': ['01.03'], 'after': ['01.03']}, dry_run=True).preview
        self.assertEqual(len(preview['dependencies']['added']), 4)
        edit_task(self.root, '01.01', also=['01.02'], changes={'requires': ['01.03'], 'after': ['01.03']})
        self.assertEqual(Tracker(self.root).status('01.01')['status'], 'blocked')
        self.assertFalse(Tracker(self.root).tasks['01.03'].done)
        edit_task(self.root, '01.01', also=['01.02'], changes={'requires': [], 'after': []})
        self.assertTrue(all(not t.metadata['requires'] and not t.metadata['after'] for t in Tracker(self.root).tasks.values()))

    def test_final_graph_validation_allows_renaming_a_mutually_dependent_joint_unit(self):
        edit_task(self.root, '01.01', also=['01.02'], changes={'unit': 'old-pair'})
        edit_task(self.root, '01.01', changes={'requires': ['01.02']})
        edit_task(self.root, '01.02', changes={'requires': ['01.01']})
        before = self.files()
        with self.assertRaisesRegex(TaskError, 'cycle'):
            edit_task(self.root, '01.01', changes={'unit': 'new-pair'})
        self.assertEqual(before, self.files())
        edit_task(self.root, '01.01', also=['01.02'], changes={'unit': 'new-pair'})
        self.assertEqual(Tracker(self.root).units['unit:new-pair'], ['01.01', '01.02'])
        edit_task(self.root, '01.01', also=['01.02'], changes={'unit': None, 'requires': []})
        self.assertIsNone(Tracker(self.root).tasks['01.01'].metadata['unit'])
        self.assertIsNone(Tracker(self.root).tasks['01.02'].metadata['unit'])

    def test_invalid_cycle_self_edge_and_cross_group_unit_publish_nothing(self):
        add_task(self.root, '02.01', title='Independent group')
        before = self.files()
        requests = [(['01.01', '01.02'], {'after': ['01.01']}),
                    (['01.01', '02.01'], {'unit': 'illegal'}),
                    (['01.01', '01.02'], {'requires': ['99.99']})]
        for ids, changes in requests:
            for preview in (True, False):
                with self.subTest(ids=ids, changes=changes, preview=preview):
                    with self.assertRaises(TaskError):
                        edit_task(self.root, ids[0], also=ids[1:], changes=changes, dry_run=preview)
                    self.assertEqual(before, self.files())

    def test_bad_shared_field_or_structure_is_not_partially_applied(self):
        before = self.files()
        for changes in [{'priority': -1}, {'priority': True}, {'title': ''}, {'title': 'x\ny'},
                        {'description': '<!-- task: {} -->'}, {'description': '```\nunterminated'},
                        {'requires': ['01.03', '01.03']}, {'unknown': True}, {}]:
            with self.subTest(changes=changes), self.assertRaises(TaskError):
                edit_task(self.root, '01.01', also=['01.02'], changes=changes)
            self.assertEqual(before, self.files())

    def test_crlf_and_replacement_lengths_preserve_other_blocks_and_notes(self):
        path = self.root / 'TASKS.md'
        path.write_bytes(path.read_bytes().replace(b'\n', b'\r\n'))
        untouched = Tracker(self.root).tasks['01.03'].body
        before = self.files()
        edit_task(self.root, '01.02', also=['01.01'], changes={'title': 'Longer 雪 title', 'description': '## Scope\n\nNew café criteria.'})
        tracker = Tracker(self.root)
        self.assertEqual(tracker.tasks['01.03'].body, untouched)
        self.assertNotIn(b'\n', path.read_bytes().replace(b'\r\n', b''))
        self.assertEqual(self.files()['DONE.md'], before['DONE.md'])
        self.assertEqual(self.files()['task-state.json'], before['task-state.json'])
        for ident in ['01.01', '01.02']:
            self.assertEqual(tracker.tasks[ident].title, 'Longer 雪 title')
            self.assertIn('café', tracker.tasks[ident].description)

    def test_shared_stdin_is_consumed_once_and_clear_description_is_explicit(self):
        with mock.patch('sys.stdin', io.StringIO('One shared Unicode 雪 description')) as stdin:
            self.cli('edit', '01.01', '--also', '01.02', '--description-file', '-')
            self.assertEqual(stdin.read(), '')
        tracker = Tracker(self.root)
        self.assertEqual(tracker.tasks['01.01'].description, tracker.tasks['01.02'].description)
        self.cli('edit', '01.01', '--also', '01.02', '--description', '')
        self.assertEqual(Tracker(self.root).tasks['01.01'].description, '')
        self.assertEqual(Tracker(self.root).tasks['01.02'].description, '')

    def test_input_file_read_once_before_exclusive_lock(self):
        from queuetie.text_input import acquire_text
        source = self.root / 'input.md'
        source.write_text('Shared file criteria', encoding='utf-8')
        phases = []
        from queuetie.storage import state_lock
        def acquire(*args, **kwargs):
            phases.append('input')
            return acquire_text(*args, **kwargs)
        def lock(root):
            phases.append('lock')
            return state_lock(root)
        with mock.patch('queuetie.text_input.acquire_text', side_effect=acquire), mock.patch('queuetie.operations.state_lock', side_effect=lock):
            edit_task(self.root, '01.01', also=['01.02'], description_file=source)
        self.assertEqual(phases, ['input', 'lock'])
        before = self.files()
        with self.assertRaises(TaskError):
            edit_task(self.root, '01.01', also=['01.02'], description_file=self.root / 'TASKS.md')
        self.assertEqual(before, self.files())

    def test_editor_and_sequence_fanout_rejected_before_project_discovery(self):
        for args in [('edit', '01.01', '--also', '01.02', '--editor'),
                     ('edit', '--sequence', 'delivery', '--also', '01.02', '--title', 'Wrong')]:
            with mock.patch('queuetie.authoring.prepare_editor') as editor, mock.patch('queuetie.cli.discover_root') as discovery:
                self.cli(*args, '--json', expected=2)
                editor.assert_not_called()
                discovery.assert_not_called()
        with self.assertRaises(TaskError):
            edit_task(self.root, '01.01', also=['01.02'], changes={'priority': 2}, expected_revision=object())

    def test_noop_and_exact_retry_preserve_bytes_mtimes_and_schema(self):
        original_schema = Tracker(self.root).state['schema']
        changes = {'priority': 1, 'description': 'Shared'}
        edit_task(self.root, '01.01', also=['01.02'], changes=changes)
        once = self.files()
        edit_task(self.root, '01.02', also=['01.01'], changes=changes)
        self.assertEqual(once, self.files())
        self.assertEqual(Tracker(self.root).state['schema'], original_schema)
        preview = edit_task(self.root, '01.01', also=['01.02'], changes=changes, dry_run=True).preview
        self.assertFalse(any(row['changed'] for row in preview['files']))
        self.assertEqual(preview['fields'], {})

    def test_preserves_completion_messages_selection_waits_and_progress_notes(self):
        note_task(self.root, '01.01', message='Keep original observation.')
        change_state(self.root, 'defer', ident='01.02', reason='Keep wait')
        change_state(self.root, 'select', ident='01.01')
        done_task(self.root, '01.03', message='Original completion')
        before = self.files()
        edit_task(self.root, '01.01', also=['01.02', '01.03'], changes={'priority': 6})
        tracker = Tracker(self.root)
        self.assertEqual(tracker.done, {'01.03'})
        self.assertEqual(tracker.active()['task'], '01.01')
        self.assertEqual(self.files()['task-state.json'], before['task-state.json'])
        self.assertEqual(self.files()['DONE.md'], before['DONE.md'])
        self.cli('check', '--generated', '--strict-evidence')

    def test_optional_items_can_be_edited_without_enabling_or_selecting_them(self):
        (self.root / 'task-policy.json').write_text('{"schema": 1, "optional_groups": ["90"]}')
        add_task(self.root, '90.01', title='Optional')
        edit_task(self.root, '01.01', also=['90.01'], changes={'priority': 1})
        self.assertFalse(Tracker(self.root).enabled('90.01'))
        self.assertFalse(Tracker(self.root).tasks['90.01'].done)
        self.assertIsNone(Tracker(self.root).active())

    def test_completed_claim_requires_explicit_reopen_before_new_blocker(self):
        done_task(self.root, '01.01', no_message=True)
        before = self.files()
        with self.assertRaises(TaskError) as error:
            edit_task(self.root, '01.01', also=['01.02'], changes={'requires': ['01.03']})
        self.assertEqual(error.exception.code, 'unmet_prerequisites')
        self.assertEqual(before, self.files())
        reopen_task(self.root, '01.01', reason='Reconsider scope')
        edit_task(self.root, '01.01', also=['01.02'], changes={'requires': ['01.03']})
        self.assertEqual(Tracker(self.root).status('01.01')['status'], 'blocked')

    def test_unedited_completed_joint_peer_cannot_acquire_new_unmet_claim(self):
        done_task(self.root, '01.01', no_message=True)
        edit_task(self.root, '01.01', changes={'unit': 'shared'})
        edit_task(self.root, '01.02', changes={'requires': ['01.03']})
        before = self.files()
        with self.assertRaises(TaskError) as error:
            edit_task(self.root, '01.02', changes={'unit': 'shared'})
        self.assertEqual(error.exception.details, {'task': '01.01', 'blockers': ['01.03']})
        self.assertEqual(before, self.files())

    def test_sequence_diamond_and_completed_gate_require_named_corrections(self):
        add_task(self.root, '01.04', title='Join', requires=['01.02', '01.03'])
        add_task(self.root, 'G01.1', title='Acceptance')
        add_task(self.root, '02.01', title='External prerequisite')
        edit_task(self.root, '01.02', also=['01.03'], changes={'requires': ['01.01']})
        change_sequence(self.root, 'add', 'ordered', title='Ordered', items=['01.02', '01.03', '01.04', 'G01.1'])
        for ident in ['01.01', '01.02', '01.03', '01.04', 'G01.1']:
            done_task(self.root, ident, no_message=True)
        before = self.files()
        with self.assertRaises(TaskError):
            edit_task(self.root, '01.02', also=['01.03'], changes={'requires': ['02.01']})
        self.assertEqual(before, self.files())
        with self.assertRaises(TaskError):
            reopen_task(self.root, '01.02', reason='New scope')
        reopen_task(self.root, '01.02', reason='New scope', also=['01.03', '01.04', 'G01.1'])
        edit_task(self.root, '01.02', also=['01.03'], changes={'requires': ['02.01']})
        tracker = Tracker(self.root)
        self.assertEqual(tracker.done, {'01.01'})
        self.assertEqual(tracker.sequences['ordered'].items, ('01.02', '01.03', '01.04', 'G01.1'))
        self.assertEqual(self.files()['DONE.md'], before['DONE.md'])
        self.cli('check', '--generated', '--strict-evidence')

    def test_interruption_before_or_after_each_publication_never_splits_targets(self):
        for name in ['TASKS.md', 'TODO.md']:
            for after in [False, True]:
                with self.subTest(name=name, after=after):
                    root = self.root / (name + str(after))
                    initialize(root)
                    for ident in ['01.01', '01.02']: add_task(root, ident, title=ident)
                    old = self.files(root)
                    def writer(path, text):
                        if path.name == name and not after: raise OSError('injected before')
                        atomic_write(path, text)
                        if path.name == name and after: raise OSError('injected after')
                    with mock.patch('queuetie.operations.atomic_write', side_effect=writer):
                        with self.assertRaises(OSError) as error:
                            edit_task(root, '01.01', also=['01.02'], changes={'priority': 8, 'title': 'Batch publication'})
                    self.assertEqual(error.exception.details['tasks'], ['01.01', '01.02'])
                    self.assertIn('sync', error.exception.details['recovery'])
                    expected = 100 if name == 'TASKS.md' and not after else 8
                    self.assertEqual([t.metadata['priority'] for t in Tracker(root).tasks.values()], [expected, expected])
                    self.assertEqual(old['task-state.json'], self.files(root)['task-state.json'])
                    self.assertEqual(old['DONE.md'], self.files(root)['DONE.md'])
                    change_state(root, 'sync')
                    self.assertEqual([t.metadata['priority'] for t in Tracker(root).tasks.values()], [expected, expected])
                    edit_task(root, '01.01', also=['01.02'], changes={'priority': 8, 'title': 'Batch publication'})
                    self.assertEqual((root / 'TODO.md').read_text(), Tracker(root).markdown())

    def test_external_edit_before_publication_is_preserved_and_batch_refused(self):
        original = Tracker.markdown
        path = self.root / 'TASKS.md'
        before = path.read_bytes()
        def interfere(tracker, count=None):
            path.write_bytes(before + b'\n<!-- external change -->\n')
            return original(tracker, count)
        with mock.patch.object(Tracker, 'markdown', interfere):
            with self.assertRaises(TaskError) as error:
                edit_task(self.root, '01.01', also=['01.02'], changes={'priority': 4})
        self.assertEqual(error.exception.code, 'conflict')
        self.assertTrue(path.read_bytes().endswith(b'<!-- external change -->\n'))
        self.assertTrue(all(t.metadata['priority'] == 100 for t in Tracker(self.root).tasks.values()))

    def test_sync_after_interruption_does_not_overwrite_a_later_manual_edit(self):
        def writer(path, text):
            atomic_write(path, text)
            if path.name == 'TASKS.md':
                path.write_bytes(path.read_bytes().replace(b'Original 3', b'Manual later title'))
        with mock.patch('queuetie.operations.atomic_write', side_effect=writer):
            with self.assertRaises(TaskError):
                edit_task(self.root, '01.01', also=['01.02'], changes={'priority': 4})
        change_state(self.root, 'sync')
        tracker = Tracker(self.root)
        self.assertEqual([tracker.tasks[i].metadata['priority'] for i in ['01.01', '01.02']], [4, 4])
        self.assertEqual(tracker.tasks['01.03'].title, 'Manual later title')
        self.cli('check', '--generated')

    def test_preview_revalidated_after_a_target_is_removed(self):
        edit_task(self.root, '01.01', also=['01.02'], changes={'priority': 4}, dry_run=True)
        remove_tasks(self.root, ['01.02'])
        before = self.files()
        with self.assertRaises(TaskError):
            edit_task(self.root, '01.01', also=['01.02'], changes={'priority': 4})
        self.assertEqual(before, self.files())

    def test_pending_receipt_is_never_recovered_by_batch_or_preview(self):
        def writer(path, text):
            atomic_write(path, text)
            if path.name == 'DONE.md': raise OSError('after journal')
        with mock.patch('queuetie.operations.atomic_write', side_effect=writer):
            with self.assertRaises(OSError): done_task(self.root, '01.01', no_message=True)
        before = self.files()
        for preview in (True, False):
            with self.assertRaises(TaskError) as error:
                edit_task(self.root, '01.02', also=['01.03'], changes={'priority': 4}, dry_run=preview)
            self.assertEqual(error.exception.code, 'recovery_pending')
            self.assertEqual(before, self.files())
        change_state(self.root, 'sync')
        edit_task(self.root, '01.02', also=['01.03'], changes={'priority': 4})

    def test_concurrent_batch_and_single_field_writers_preserve_both_changes(self):
        env = dict(os.environ, PYTHONPATH=str(SOURCE / 'src'))
        commands = [('edit', '01.01', '--also', '01.02', '--priority', '7'),
                    ('edit', '01.02', '--description', 'Concurrent description')]
        children = [subprocess.Popen([sys.executable, '-m', 'queuetie', '--root', str(self.root), *args],
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env) for args in commands]
        try:
            for child in children:
                out, err = child.communicate(timeout=60)
                self.assertEqual(child.returncode, 0, out + err)
        finally:
            for child in children:
                if child.poll() is None: child.kill()
                child.communicate()
        tracker = Tracker(self.root)
        self.assertEqual([tracker.tasks[i].metadata['priority'] for i in ['01.01', '01.02']], [7, 7])
        self.assertEqual(tracker.tasks['01.02'].description, 'Concurrent description')
        self.assertEqual((self.root / 'TODO.md').read_text(), tracker.markdown())

    def test_shell_completion_offers_live_unused_ids_not_reopen_impact(self):
        remove_tasks(self.root, ['01.03'])
        prefix = ['--root', str(self.root), 'edit', '01.01', '--also']
        self.assertEqual(suggest([*prefix, '']), ['01.02'])
        self.assertEqual(suggest([*prefix, '01.02', '']), [])
        self.assertEqual(suggest([*prefix, '01.02', '--also', '']), [])
        self.assertIn('--also', suggest(['edit', '01.01', '--a']))
        self.assertNotIn('--also', suggest(['edit', '--sequence', 'delivery', '--a']))

    def test_custom_paths_use_configured_forecast_without_new_state_fields(self):
        root = self.root / 'custom'
        initialize(root, paths={'tasks': 'plan/WORK.md', 'todo': 'views/NEXT.md', 'done': 'notes/FINISHED.md'})
        p = root / 'queuetie.toml'
        p.write_text(p.read_text().replace('forecast_length = 10', 'forecast_length = 1'))
        for ident in ['01.01', '01.02', '01.03']: add_task(root, ident, title=ident)
        before = self.files(root)
        updated = edit_task(root, '01.02', also=['01.03'], changes={'priority': 2})
        self.assertEqual((root / 'views/NEXT.md').read_text(), updated.markdown(1))
        self.assertEqual(before['task-state.json'], self.files(root)['task-state.json'])
        self.assertEqual(before['notes/FINISHED.md'], self.files(root)['notes/FINISHED.md'])


if __name__ == '__main__':
    unittest.main()
