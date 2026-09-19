"""Stable identity capture over live, archived and tombstoned catalogues."""
import json
import os
import subprocess
import sys
from unittest import mock
from queuetie.allocation import allocate_id
from queuetie.operations import add_task, initialize, done_task, change_state
from queuetie.removal import remove_tasks
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker
from queuetie.errors import TaskError
from test_product import ProductCase, ROOT


class AllocationTests(ProductCase):
    def test_title_only_auto_add_returns_real_identity_and_pending_view(self):
        initialize(self.root)
        row = json.loads(self.cli('add', '--title', 'Capture café 雪', '--json').stdout)['data']
        self.assertEqual(row['task'], '01.01')
        self.assertEqual(row['state'], 'pending')
        self.assertIn('TASKS.md#todo-01-01', (self.root / 'TODO.md').read_text())
        self.assertEqual(Tracker(self.root).tasks['01.01'].title, 'Capture café 雪')
        self.assertIn('Added 01.02:', self.cli('add', '--title', 'Next').stdout)
        self.cli('check', '--generated')

    def test_python_operation_returns_assigned_id_on_snapshot(self):
        initialize(self.root)
        result = add_task(self.root, title='API')
        self.assertEqual(result.added_task, '01.01')
        self.assertIn(result.added_task, result.tasks)
        self.assertNotIn('added_task', result.state)

    def test_gaps_and_descendants_reserve_ancestor_number(self):
        initialize(self.root)
        for ident in ('01.03', '01.08.9', '01.00012', 'G01.200', '02.900'):
            add_task(self.root, ident, title=ident)
        result = add_task(self.root, title='Above the gap')
        self.assertEqual(result.added_task, '01.13')
        self.assertEqual(result.tasks['01.00012'].id, '01.00012')

    def test_archived_highest_id_is_not_reused(self):
        initialize(self.root)
        add_task(self.root, '01.77', title='Archived')
        remove_tasks(self.root, ['01.77'])
        self.assertEqual(add_task(self.root, title='New').added_task, '01.78')

    def test_retirement_anchor_survives_loss_of_archive(self):
        initialize(self.root)
        path = self.root / 'TASKS.md'
        path.write_text(path.read_text() + '\n<a id="todo-01-103-8"></a>\n')
        self.assertEqual(add_task(self.root, title='Anchor reserved').added_task, '01.104')

    def test_fenced_anchor_examples_do_not_reserve_ids(self):
        initialize(self.root)
        path = self.root / 'TASKS.md'
        path.write_text(path.read_text() + '\n```html\n<a id="todo-01-999"></a>\n```\n')
        self.assertEqual(add_task(self.root, title='Real').added_task, '01.01')

    def test_large_components_have_no_fixed_width_or_int_conversion_limit(self):
        initialize(self.root)
        huge = '9' * 4500
        add_task(self.root, '01.' + huge, title='Large stable ID')
        self.assertEqual(add_task(self.root, title='Larger').added_task, '01.1' + '0' * 4500)
        self.cli('check', '--generated')

    def test_completed_items_still_reserve_their_numbers(self):
        initialize(self.root)
        add_task(self.root, '01.02', title='Done')
        done_task(self.root, '01.02', message='Test evidence.')
        self.assertEqual(add_task(self.root, title='Pending').added_task, '01.03')

    def test_invalid_auto_description_does_not_consume_identity(self):
        initialize(self.root)
        before = self.files()
        self.cli('add', '--title', 'Not created', '--description', '\x01<!-- task: {} -->', expected=2)
        self.assertEqual(before, self.files())
        self.assertEqual(add_task(self.root, title='Actual').added_task, '01.01')

    def test_concurrent_cli_adds_have_unique_ids_matching_returned_titles(self):
        initialize(self.root)
        env = dict(os.environ, PYTHONPATH=str(ROOT / 'src'))
        children = [subprocess.Popen([sys.executable, '-m', 'queuetie', '--root', str(self.root),
                      'add', '--title', f'Concurrent {n}', '--json'], env=env,
                      stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for n in range(8)]
        rows = []
        try:
            for child in children:
                out, err = child.communicate(timeout=30)
                self.assertEqual(child.returncode, 0, out + err)
                rows.append(json.loads(out)['data'])
        finally:
            for child in children:
                if child.poll() is None:
                    child.kill()
                child.communicate()
        self.assertEqual({r['task'] for r in rows}, {f'01.{n:02}' for n in range(1, 9)})
        tracker = Tracker(self.root)
        for row in rows:
            self.assertEqual(tracker.tasks[row['task']].title, row['title'])
        self.cli('check', '--generated')

    def test_publication_failure_reports_candidate_and_sync_keeps_it_reserved(self):
        for boundary in ('TASKS.md', 'TODO.md'):
            with self.subTest(boundary=boundary):
                import tempfile
                from pathlib import Path
                with tempfile.TemporaryDirectory() as path:
                    root = Path(path)
                    initialize(root)
                    def writer(p, text):
                        if p.name == boundary:
                            raise OSError('injected add failure')
                        atomic_write(p, text)
                    with mock.patch('queuetie.operations.atomic_write', side_effect=writer):
                        with self.assertRaisesRegex(OSError, 'add candidate 01.01'):
                            add_task(root, title='Candidate')
                    present = '01.01' in Tracker(root).tasks
                    self.assertEqual(present, boundary == 'TODO.md')
                    change_state(root, 'sync')
                    self.assertEqual(add_task(root, title='New request').added_task,
                                     '01.02' if present else '01.01')

    def test_failure_after_catalogue_replace_reports_durable_identity(self):
        initialize(self.root)
        def writer(p, text):
            atomic_write(p, text)
            if p.name == 'TASKS.md':
                raise OSError('after replace')
        with mock.patch('queuetie.operations.atomic_write', side_effect=writer):
            with self.assertRaisesRegex(OSError, 'add candidate 01.01'):
                add_task(self.root, title='Durable')
        self.assertEqual(Tracker(self.root).tasks['01.01'].title, 'Durable')
        self.cli('sync')
        self.assertEqual(add_task(self.root, title='Next').added_task, '01.02')

    def test_auto_id_does_not_bypass_completed_gate(self):
        initialize(self.root)
        add_task(self.root, 'G01.1', title='Gate')
        done_task(self.root, 'G01.1', message='Empty group complete.')
        before = self.files()
        self.cli('add', '--title', 'New work', expected=2)
        self.assertEqual(before, self.files())

    def test_sequence_creation_still_requires_named_identity(self):
        initialize(self.root)
        before = self.files()
        self.cli('add', '--sequence', '--title', 'Missing name', expected=2)
        self.assertEqual(before, self.files())
