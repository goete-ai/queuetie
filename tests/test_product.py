"""Standalone product contracts: init, editable fields, status, paths, and messages."""
from __future__ import annotations
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
from queuetie.catalogue import read_tasks
from queuetie.config import Config, DEFAULT_FILES, discover_root
from queuetie.errors import TaskError
from queuetie.operations import add_task, done_task, edit_task, initialize, change_state
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker

ROOT = Path(__file__).resolve().parents[1]


class ProductCase(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='queuetie-product-')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def cli(self, *args, cwd=None, expected=0):
        env = dict(os.environ, PYTHONPATH=str(ROOT / 'src'))
        result = subprocess.run([sys.executable, '-m', 'queuetie', *args],
                                cwd=cwd or self.root, env=env, text=True,
                                capture_output=True, timeout=30)
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        self.assertNotIn('Traceback', result.stderr)
        return result

    def files(self):
        return {str(p.relative_to(self.root)): (p.read_bytes(), p.stat().st_mtime_ns)
                for p in self.root.rglob('*') if p.is_file() and p.name != '.task-state.lock'}

    def setup_tasks(self):
        initialize(self.root)
        add_task(self.root, '01.01', title='First', description='First acceptance criteria.')
        add_task(self.root, '01.02', title='Second', description='Second acceptance criteria.')
        return Tracker(self.root)


class InitTests(ProductCase):
    def test_empty_directory_initializes_without_git_or_fake_tasks(self):
        self.cli('init')
        self.assertEqual(Tracker(self.root).tasks, {})
        self.assertFalse((self.root / '.git').exists())
        self.assertFalse((self.root / 'task-policy.json').exists())
        self.assertEqual(json.loads(self.cli('status', '--json').stdout)['data']['pending'], 0)
        self.cli('check', '--generated')
        self.assertEqual(self.cli('plan', '--id').stdout.strip(), 'no_task')

    def test_repeated_init_is_byte_and_mtime_idempotent(self):
        self.setup_tasks()
        change_state(self.root, 'select', ident='01.01')
        before = self.files()
        self.cli('init')
        self.assertEqual(before, self.files())

    def test_nested_paths_with_spaces_generate_correct_relative_links(self):
        self.cli('init', '--tasks-file', 'planning/All tasks.md', '--todo-file', 'views/TODO.md',
                 '--done-file', 'history/Finished.md', '--state-file', '.queuetie/state.json',
                 '--policy-file', '.queuetie/policy.json')
        self.cli('add', '01.01', '--title', 'Track café')
        view = (self.root / 'views/TODO.md').read_text()
        self.assertIn('../planning/All%20tasks.md#todo-01-01', view)
        self.assertIn('../history/Finished.md', view)
        self.cli('done', '01.01', '-m', 'Verified café.')
        done = (self.root / 'history/Finished.md').read_text()
        self.assertIn('../planning/All%20tasks.md#todo-01-01', done)
        self.assertFalse((self.root / 'TASKS.md').exists())
        self.cli('check', '--generated')

    def test_init_can_create_new_root_and_root_flag_works_on_both_sides(self):
        child = self.root / 'new project'
        self.cli('--root', str(child), 'init')
        self.cli('add', '01.01', '--title', 'New', '--root', str(child))
        status = json.loads(self.cli('--json', '--root', str(child), 'status', '01.01').stdout)['data']
        self.assertEqual(status['title'], 'New')

    def test_discovery_from_subdirectory_and_init_does_not_adopt_parent(self):
        initialize(self.root)
        child = self.root / 'subdir'
        child.mkdir()
        self.assertEqual(discover_root(child), self.root.resolve())
        self.cli('add', '01.01', '--title', 'Parent task', cwd=child)
        self.cli('init', cwd=child)
        self.assertEqual(discover_root(child), child.resolve())
        self.assertEqual(len(Tracker(child).tasks), 0)
        self.assertEqual(len(Tracker(self.root).tasks), 1)

    def test_init_refuses_changed_paths_without_resetting_project(self):
        self.setup_tasks()
        before = self.files()
        self.cli('init', '--tasks-file', 'other.md', expected=2)
        self.assertEqual(before, self.files())

    def test_init_refuses_orphan_state_or_existing_todo_without_catalogue(self):
        for name in ('task-state.json', 'TODO.md'):
            with self.subTest(name=name):
                path = self.root / name
                path.write_text('Preserve my existing file.\n')
                before = self.files()
                self.cli('init', expected=2)
                self.assertEqual(before, self.files())
                path.unlink()

    def test_init_validates_existing_catalogue_before_writing_configuration(self):
        (self.root / 'TASKS.md').write_text('- [ ] **01.01 — Missing anchor and metadata**\n')
        before = self.files()
        self.cli('init', expected=2)
        self.assertEqual(before, self.files())

    def test_init_recovers_each_interrupted_publication_without_overwriting_notes(self):
        for boundary in ('queuetie.toml', 'TASKS.md', 'task-state.json', 'DONE.md', 'TODO.md'):
            with self.subTest(boundary=boundary), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                def writer(path, text):
                    if path.name == boundary:
                        raise OSError('injected init interruption')
                    atomic_write(path, text)
                with mock.patch('queuetie.operations.atomic_write', side_effect=writer):
                    with self.assertRaises(OSError):
                        initialize(root)
                initialize(root)
                self.assertEqual(Tracker(root).tasks, {})
                before = {p.name: p.read_bytes() for p in root.iterdir() if p.is_file()}
                initialize(root)
                self.assertEqual(before, {p.name: p.read_bytes() for p in root.iterdir() if p.is_file()})

    def test_optional_policy_is_created_only_when_requested_and_is_idempotent(self):
        self.cli('init', '--optional-group', '13')
        self.cli('add', '13.01', '--title', 'Optional')
        summary = json.loads(self.cli('status', '--json').stdout)['data']
        self.assertEqual(summary['optional_excluded_pending'], 1)
        before = self.files()
        self.cli('init', '--optional-group', '13')
        self.assertEqual(before, self.files())
        self.cli('init', '--optional-group', '12', expected=2)
        self.assertEqual(before, self.files())


class ConfigTests(ProductCase):
    def test_path_escapes_collisions_and_reserved_paths_are_rejected(self):
        for path in ('../escape.md', '/tmp/escape.md', 'TODO.md', 'queuetie.toml',
                     '.task-state.lock', '.git/config', '.', 'bad\npath'):
            with self.subTest(path=path):
                with self.assertRaises(TaskError):
                    Config(self.root, {**DEFAULT_FILES, 'tasks': path})
        with self.assertRaises(TaskError):
            Config(self.root, {**DEFAULT_FILES, 'tasks': 'data', 'todo': 'data/TODO.md'})

    def test_symlink_components_and_hardlinked_outputs_are_rejected(self):
        target = self.root / 'real'
        target.mkdir()
        (self.root / 'linked').symlink_to(target, target_is_directory=True)
        with self.assertRaisesRegex(TaskError, 'symlink'):
            Config(self.root, {**DEFAULT_FILES, 'tasks': 'linked/tasks.md'})
        (self.root / 'TASKS.md').write_text('# Catalogue\n')
        os.link(self.root / 'TASKS.md', self.root / 'TODO.md')
        with self.assertRaisesRegex(TaskError, 'same file'):
            Config.load(self.root)

    def test_malformed_and_unknown_configuration_has_clean_cli_errors(self):
        for value in ('schema = "1"\n', 'schema = 1\nunknown = true\n', 'invalid [[',
                      'schema=1\n[files]\ntasks=3\n', 'schema=1\n[files]\nunknown="a"\n'):
            with self.subTest(value=value):
                (self.root / 'queuetie.toml').write_text(value)
                before = self.files()
                self.cli('status', expected=2)
                self.assertEqual(before, self.files())

    def test_foreign_checkpoint_is_untouched_and_cannot_change_selection(self):
        self.setup_tasks()
        path = self.root / '.codette_checkpoint.json'
        path.write_bytes(b'not even JSON; an unrelated program owns this\n')
        before = path.read_bytes()
        self.cli('select', '01.01')
        self.cli('done', '01.01', '-m', 'Tested.')
        self.assertEqual(before, path.read_bytes())
        self.assertIsNone(Tracker(self.root).active())


class EditingTests(ProductCase):
    def test_title_only_preserves_all_other_catalogue_bytes_and_journal(self):
        self.setup_tasks()
        path = self.root / 'TASKS.md'
        path.write_bytes(path.read_bytes().replace(b'\n', b'\r\n'))
        (self.root / 'DONE.md').write_bytes(b'# Existing journal\r\n\r\nPreserve this.\r\n')
        before = self.files()
        self.cli('edit', '01.01', '--title', 'Renamed café')
        self.assertEqual(path.read_bytes(), before['TASKS.md'][0].replace(b'01.01 \xe2\x80\x94 First',
                          '01.01 — Renamed café'.encode(), 1))
        self.assertEqual(self.files()['DONE.md'], before['DONE.md'])
        self.assertEqual(self.files()['task-state.json'], before['task-state.json'])
        self.cli('check', '--generated')

    def test_multi_field_edit_changes_planning_and_preserves_unedited_task(self):
        tracker = self.setup_tasks()
        second = tracker.tasks['01.02'].body
        self.cli('edit', '01.01', '--title', 'New title', '--priority', '0',
                 '--description', '## Scope\n\n- Verify the new behavior.\n\n### Notes\nKeep these.',
                 '--requires', '01.02', '--after')
        tracker = Tracker(self.root)
        self.assertEqual(tracker.tasks['01.02'].body, second)
        self.assertEqual(tracker.status('01.01')['status'], 'blocked')
        self.assertIn('### Notes', tracker.tasks['01.01'].description)
        self.assertEqual(tracker.plan(1)['forecast'][0]['tasks'], ['01.02'])
        self.cli('edit', '01.01', '--requires')
        self.assertEqual(Tracker(self.root).plan(1)['forecast'][0]['tasks'], ['01.01'])

    def test_description_file_and_explicit_empty_description(self):
        self.setup_tasks()
        path = self.root / 'description.md'
        path.write_text('## New criteria\n\n- Unicode café, 雪, and tests.\n')
        self.cli('edit', '01.01', '--description-file', str(path))
        self.assertEqual(Tracker(self.root).tasks['01.01'].description, path.read_text().strip())
        self.cli('edit', '01.01', '--description', '')
        self.assertEqual(Tracker(self.root).tasks['01.01'].description, '')

    def test_unit_membership_can_be_assigned_and_cleared(self):
        self.setup_tasks()
        self.cli('edit', '01.01', '--unit', 'shared')
        self.cli('edit', '01.02', '--unit', 'shared')
        self.assertEqual(Tracker(self.root).units['unit:shared'], ['01.01', '01.02'])
        self.cli('edit', '01.01', '--clear-unit')
        self.assertIsNone(Tracker(self.root).tasks['01.01'].metadata['unit'])

    def test_edit_separate_fields_and_noop_updates_are_idempotent(self):
        self.setup_tasks()
        self.cli('edit', '01.01', '--title', 'Updated')
        self.cli('edit', '01.01', '--priority', '4')
        before = self.files()
        self.cli('edit', '01.01', '--title', 'Updated', '--priority', '4')
        self.assertEqual(before, self.files())

    def test_invalid_fields_and_structural_injection_fail_without_writes(self):
        self.setup_tasks()
        cases = [(), ('--priority', '-1'), ('--title', ''), ('--title', 'line\nbreak'),
                 ('--requires', '99.99'), ('--requires', '01.01'), ('--unit', 'Bad Unit'),
                 ('--description', '<!-- task: {} -->'),
                 ('--description', '<a id="todo-99-01"></a>'),
                 ('--description', '## 99 — Fake group'), ('--description', '```\nunclosed')]
        for args in cases:
            with self.subTest(args=args):
                before = self.files()
                self.cli('edit', '01.01', *args, expected=2)
                self.assertEqual(before, self.files())

    def test_cycle_is_rejected_before_mutating_any_file(self):
        self.setup_tasks()
        self.cli('edit', '01.02', '--requires', '01.01')
        before = self.files()
        self.cli('edit', '01.01', '--after', '01.02', expected=2)
        self.assertEqual(before, self.files())

    def test_description_cannot_be_one_of_the_managed_files(self):
        self.setup_tasks()
        before = self.files()
        self.cli('edit', '01.01', '--description-file', 'TASKS.md', expected=2)
        self.assertEqual(before, self.files())

    def test_fenced_examples_are_not_tasks_or_metadata_and_round_trip(self):
        initialize(self.root)
        description = ('## Example\n\n```markdown\n<a id="todo-99-01"></a>\n'
                       '- [ ] **99.01 — Not an actual task**\n<!-- task: {} -->\n```\n\nReal prose.')
        add_task(self.root, '01.01', title='Actual task', description=description)
        tracker = Tracker(self.root)
        self.assertEqual(list(tracker.tasks), ['01.01'])
        self.assertEqual(tracker.tasks['01.01'].description, description)
        self.cli('edit', '01.01', '--title', 'Still actual')
        self.assertEqual(Tracker(self.root).tasks['01.01'].description, description)

    def test_manual_concurrent_edit_is_detected_not_overwritten(self):
        self.setup_tasks()
        path = self.root / 'TASKS.md'
        before = path.read_bytes()
        original = Tracker.markdown
        def render_with_edit(tracker, count=10):
            path.write_bytes(before + b'\n<!-- manual editor change -->\n')
            return original(tracker, count)
        with mock.patch.object(Tracker, 'markdown', render_with_edit):
            with self.assertRaisesRegex(TaskError, 'changed during publication'):
                edit_task(self.root, '01.01', changes={'title': 'Must not publish'})
        self.assertEqual(path.read_bytes(), before + b'\n<!-- manual editor change -->\n')
        self.assertEqual(Tracker(self.root).tasks['01.01'].title, 'First')

    def test_edit_retry_repairs_interrupted_derived_view(self):
        self.setup_tasks()
        def writer(path, text):
            if path.name == 'TODO.md':
                raise OSError('injected view interruption')
            atomic_write(path, text)
        with mock.patch('queuetie.operations.atomic_write', side_effect=writer):
            with self.assertRaises(OSError):
                edit_task(self.root, '01.01', changes={'title': 'Durable canonical title'})
        self.assertEqual(Tracker(self.root).tasks['01.01'].title, 'Durable canonical title')
        self.cli('edit', '01.01', '--title', 'Durable canonical title')
        self.cli('check', '--generated')

    def test_concurrent_disjoint_field_edits_do_not_lose_updates(self):
        self.setup_tasks()
        env = dict(os.environ, PYTHONPATH=str(ROOT / 'src'))
        commands = [('--title', 'Concurrent title'), ('--priority', '8'), ('--description', 'Concurrent description')]
        children = [subprocess.Popen([sys.executable, '-m', 'queuetie', '--root', str(self.root),
                                      'edit', '01.01', *args], env=env,
                                     stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for args in commands]
        try:
            for child in children:
                out, err = child.communicate(timeout=30)
                self.assertEqual(child.returncode, 0, out + err)
        finally:
            for child in children:
                if child.poll() is None:
                    child.kill()
                    child.communicate()
        task = Tracker(self.root).tasks['01.01']
        self.assertEqual((task.title, task.metadata['priority'], task.description),
                         ('Concurrent title', 8, 'Concurrent description'))
        self.cli('check', '--generated')

    def test_add_rejects_duplicates_and_invalid_ids(self):
        self.setup_tasks()
        for ident in ('01.01', 'anything', '1.1', '01.١'):
            with self.subTest(ident=ident):
                before = self.files()
                self.cli('add', ident, '--title', 'Do not add', expected=2)
                self.assertEqual(before, self.files())

    def test_add_places_implementation_before_its_group_gates(self):
        initialize(self.root)
        add_task(self.root, '01.01', title='Foundation')
        add_task(self.root, 'G01.1', title='Integration gate')
        add_task(self.root, '02.01', title='Next group')
        add_task(self.root, '01.02', title='Additional implementation')
        self.assertEqual(list(Tracker(self.root).tasks), ['01.01', '01.02', 'G01.1', '02.01'])
        self.assertIn('01.02', [x['task'] for x in Tracker(self.root).status('G01.1')['blockers']])

    def test_completed_gate_cannot_silently_accept_new_unfinished_child(self):
        initialize(self.root)
        add_task(self.root, '01.01', title='Foundation')
        add_task(self.root, 'G01.1', title='Gate')
        done_task(self.root, '01.01', message='Passed.')
        done_task(self.root, 'G01.1', message='Integrated.')
        before = self.files()
        self.cli('add', '01.01.1', '--title', 'New child', expected=2)
        self.assertEqual(before, self.files())


class StatusAndCompletionTests(ProductCase):
    def test_status_is_read_only_and_reports_active_ready_blocked_done(self):
        self.setup_tasks()
        self.cli('edit', '01.02', '--requires', '01.01')
        before = self.files()
        self.assertEqual(json.loads(self.cli('status', '01.01', '--json').stdout)['data']['status'], 'ready')
        self.assertEqual(json.loads(self.cli('status', '01.02', '--json').stdout)['data']['status'], 'blocked')
        self.cli('status', '01.99', expected=2)
        self.assertEqual(before, self.files())
        self.cli('select', '01.01')
        status = json.loads(self.cli('status', '01.01', '--json').stdout)['data']
        self.assertEqual(status['status'], 'active')
        self.assertIsNone(status['head'])
        self.cli('done', '01.01', '-m', 'Verified.')
        self.assertEqual(Tracker(self.root).status('01.01')['status'], 'done')
        self.assertEqual(Tracker(self.root).status('01.02')['status'], 'ready')

    def test_required_message_and_mutually_exclusive_omission_flag(self):
        self.setup_tasks()
        for args in ((), ('-m', ''), ('--message', ' \n\t'), ('-m', 'yes', '--no-message')):
            with self.subTest(args=args):
                before = self.files()
                self.cli('done', '01.01', *args, expected=2)
                self.assertEqual(before, self.files())

    def test_no_message_is_explicitly_recorded_and_retry_is_idempotent(self):
        self.setup_tasks()
        self.cli('done', '01.01', '--no-message')
        self.assertTrue(Tracker(self.root).tasks['01.01'].done)
        self.assertIn('No completion message supplied (--no-message)', (self.root / 'DONE.md').read_text())
        before = self.files()
        self.cli('done', '01.01', '--no-message')
        self.assertEqual(before, self.files())

    def test_message_file_completes_independent_items(self):
        self.setup_tasks()
        message = self.root / 'message.md'
        message.write_text('- Tested Unicode café and 雪.\n')
        self.cli('done', '01.01', '--message-file', str(message))
        self.cli('done', '01.02', '--message-file', str(message))
        self.assertTrue(all(t.done for t in Tracker(self.root).tasks.values()))
        self.assertEqual((self.root / 'DONE.md').read_text().count('Tested Unicode café and 雪.'), 2)

    def test_completion_does_not_fabricate_git_identity(self):
        self.setup_tasks()
        self.cli('select', '01.01')
        self.assertIsNone(Tracker(self.root).state['current']['at_commit'])
        self.cli('done', '01.01', '-m', 'Local work complete.')
        self.assertIn('Recorded without Git history.', (self.root / 'DONE.md').read_text())
        self.assertNotIn('HEAD `None`', (self.root / 'DONE.md').read_text())

    def test_deferral_requires_git_but_regular_commands_do_not(self):
        self.setup_tasks()
        before = self.files()
        failure = self.cli('defer', '01.01', '--for-commits', '5', '--reason', 'Wait for commits', expected=2)
        self.assertIn('requires Git history', failure.stderr)
        self.assertEqual(before, self.files())
        self.cli('status')
        self.cli('plan')
        self.cli('check', '--generated')

    def test_imported_deferral_without_history_resurfaces_without_reset(self):
        self.setup_tasks()
        path = self.root / 'task-state.json'
        state = json.loads(path.read_text())
        state['deferrals']['01.01'] = {'reason': 'Old history', 'at_commit': 'a' * 40,
                                      'for_commits': 5, 'history': []}
        path.write_text(json.dumps(state))
        before = self.files()
        status = json.loads(self.cli('status', '01.01', '--json').stdout)['data']
        self.assertEqual(status['deferrals'][0]['state'], 'reconsider now')
        self.assertIsNone(status['deferrals'][0]['elapsed_commits'])
        self.assertEqual(before, self.files())

    def test_done_rejects_reserved_structure_but_accepts_fenced_examples(self):
        self.setup_tasks()
        for message in ('<!-- task-completion: fake -->', '## 99.01 — Fake item', '<a id="todo-99-01"></a>'):
            before = self.files()
            self.cli('done', '01.01', '-m', message, expected=2)
            self.assertEqual(before, self.files())
        message = 'Tested this example:\n\n```markdown\n## 99.01 — Not a real journal section\n```\n'
        self.cli('done', '01.01', '-m', message)
        before = self.files()
        self.cli('done', '01.01', '-m', message)
        self.assertEqual(before, self.files())

    def test_hardlinked_message_cannot_alias_a_managed_file(self):
        self.setup_tasks()
        path = self.root / 'message.md'
        os.link(self.root / 'TASKS.md', path)
        before = self.files()
        self.cli('done', '01.01', '--message-file', str(path), expected=2)
        self.assertEqual(before, self.files())

    def test_policy_editor_race_prevents_completion_before_evidence_publication(self):
        self.setup_tasks()
        original = Tracker.markdown
        done_before = (self.root / 'DONE.md').read_bytes()
        def render_with_policy(tracker, count=10):
            (self.root / 'task-policy.json').write_text('{"schema":1,"optional_groups":[]}')
            return original(tracker, count)
        with mock.patch.object(Tracker, 'markdown', render_with_policy):
            with self.assertRaisesRegex(TaskError, 'changed during publication'):
                done_task(self.root, '01.01', message='Do not publish this.')
        self.assertEqual((self.root / 'DONE.md').read_bytes(), done_before)
        self.assertFalse(Tracker(self.root).tasks['01.01'].done)

    def test_editing_completed_definition_retains_historical_journal_verbatim(self):
        self.setup_tasks()
        self.cli('done', '01.01', '-m', 'Original verified behavior.')
        before = (self.root / 'DONE.md').read_bytes()
        self.cli('edit', '01.01', '--title', 'Clarified definition', '--description', 'Clarification only.')
        self.assertEqual((self.root / 'DONE.md').read_bytes(), before)
        self.assertTrue(Tracker(self.root).tasks['01.01'].done)

    def test_sync_custom_forecast_can_be_checked_with_same_count(self):
        self.setup_tasks()
        self.cli('sync', '--next', '1')
        self.cli('check', '--generated', '--next', '1')
        self.cli('check', '--generated', expected=2)
        self.cli('sync')
        self.cli('check', '--generated')

    def test_missing_git_executable_does_not_break_basic_tracker(self):
        self.setup_tasks()
        with mock.patch('queuetie.history._run', side_effect=FileNotFoundError('no Git installed')):
            tracker = Tracker(self.root)
            self.assertIsNone(tracker.head)
            self.assertEqual(tracker.status('01.01')['status'], 'ready')
            done_task(self.root, '01.01', message='No Git required.')
        self.assertTrue(Tracker(self.root).tasks['01.01'].done)

    def test_atomic_write_preserves_file_mode_and_cleans_temporary_files(self):
        path = self.root / 'note.md'
        path.write_text('old')
        path.chmod(0o640)
        atomic_write(path, 'new café\r\n')
        self.assertEqual(path.stat().st_mode & 0o777, 0o640)
        self.assertEqual(path.read_bytes(), 'new café\r\n'.encode())
        self.assertEqual([p.name for p in self.root.iterdir()], ['note.md'])


if __name__ == '__main__':
    unittest.main()
