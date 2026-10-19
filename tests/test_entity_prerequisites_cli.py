"""Native CLI parity and publication boundaries for typed prerequisites."""
import json
from unittest import mock

import test_entity_prerequisites as support
from disposition_storage_support import managed
from queuetie.errors import TaskError
from queuetie.journal import read_journal
from queuetie.operations import change_state, done_task
from queuetie.prerequisite_ops import change_prerequisites
from queuetie.references import inspect
from queuetie.shell_completion import suggest
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker
from queuetie.validation import check_project
from test_product import ProductCase


class EntityPrerequisiteCliTests(ProductCase):
    world = support.EntityPrerequisiteTests.world
    edit = support.EntityPrerequisiteTests.edit

    def test_native_cli_preview_apply_inspect_and_bulk_match_callable(self):
        self.world(paths={'tasks': 'planning/Work.md', 'done': 'history/Done.md',
                          'todo': 'views/Next.md', 'state': '.local/state.json'})
        raw = support.request(dict(dependent='release:b:acceptance', requires=['sequence:a:implementation']))
        saved = managed(self.root)
        _, called = change_prerequisites(self.root, raw, dry_run=True)
        operands = ('prerequisites', 'release:b:acceptance', '--requires', 'sequence:a:implementation')
        preview = json.loads(self.cli(*operands, '--dry-run', '--json').stdout)['data']
        self.assertEqual(called, preview)
        self.assertEqual(saved, managed(self.root))
        self.cli(*operands, '--expected-revision', preview['revision'], '--json')
        native = json.loads(self.cli('prerequisites', 'sequence:a:implementation', '--json').stdout)['data']
        self.assertEqual(native, inspect(Tracker(self.root), 'sequence:a:implementation'))
        dependencies = json.loads(self.cli('status', 'G46.1', '--dependencies', '--json').stdout)['data']
        self.assertEqual(dependencies['references'][0]['scope']['items'], ['03.01', 'G41.1'])
        raw = support.request(dict(dependent='milestone:a:acceptance', requires=['task:01.01:completion']),
                              dict(dependent='release:b:acceptance', requires=['milestone:a:acceptance']))
        path = self.root / 'proposal.json'
        path.write_text(json.dumps(raw), encoding='utf-8')
        _, called = change_prerequisites(self.root, raw, dry_run=True)
        native = json.loads(self.cli('prerequisites', '--request-file', str(path), '--dry-run', '--json').stdout)['data']
        self.assertEqual(called, native)
        self.cli('prerequisites', '--request-file', str(path), '--expected-revision', native['revision'])
        self.cli('check', '--generated', '--strict-evidence')

    def test_invalid_cli_requests_and_read_only_completion(self):
        self.world()
        saved = managed(self.root)
        for args in ((), ('sequence:a',), ('sequence:a:implementation', '--requires', '01.01'),
                     ('--requires', '01.01'), ('01.01', '--request-file', 'missing'),
                     ('01.01', '--dry-run'), ('task:G41:completion',)):
            self.cli('prerequisites', *args, '--json', expected=2)
            self.assertEqual(saved, managed(self.root))
        root = ['--root', str(self.root)]
        self.assertIn('sequence:a:acceptance', suggest([*root, 'prerequisites', 'sequence:']))
        self.assertIn('sequence:a:implementation', suggest([*root, 'edit', '01.01', '--requires', 'sequence:']))
        self.assertEqual(saved, managed(self.root))

    def test_bulk_authoritative_write_and_generated_view_recovery_preserve_crlf(self):
        self.world()
        path = self.root / 'TASKS.md'
        atomic_write(path, path.read_text().replace('\n', '\r\n'))
        change_state(self.root, 'sync')
        before = Tracker(self.root)
        def write(path, text):
            if path.name == 'TODO.md':
                raise OSError('interrupted derived view')
            atomic_write(path, text)
        raw = support.request(dict(dependent='02.01', requires=['task:01.01:completion']),
                              dict(dependent='release:b:acceptance', requires=['sequence:a:implementation']))
        with mock.patch('queuetie.operations.atomic_write', side_effect=write), self.assertRaises(OSError):
            change_prerequisites(self.root, raw)
        tracker = Tracker(self.root)
        self.assertEqual(tracker.tasks['02.01'].metadata['requires'], ['task:01.01:completion'])
        self.assertEqual(tracker.tasks['G46.1'].metadata['requires'], ['sequence:a:implementation'])
        self.assertEqual(before.tasks['05.01'].body, tracker.tasks['05.01'].body)
        self.assertNotIn(b'\n', path.read_bytes().replace(b'\r\n', b''))
        with self.assertRaises(TaskError):
            check_project(tracker, generated=True)
        # Exact assignment retry is a no-op; sync owns generated-view repair.
        self.assertFalse(change_prerequisites(self.root, raw)[1]['changed'])
        change_state(self.root, 'sync')
        check_project(Tracker(self.root), generated=True, strict_evidence=True)

    def test_typed_acceptance_completion_recovers_exact_native_cycle(self):
        self.world()
        self.edit('release:b:acceptance', ['sequence:a:acceptance'])
        done_task(self.root, '03.01', message='Implementation tested')
        def write(path, text):
            atomic_write(path, text)
            if path.name == 'DONE.md':
                raise OSError('interrupted typed acceptance')
        with mock.patch('queuetie.operations.atomic_write', side_effect=write), self.assertRaises(OSError):
            done_task(self.root, 'G41.1', message='Sequence accepted')
        receipt = json.loads((self.root / 'task-state.json').read_text())['pending_completion']
        self.assertEqual(receipt['acceptance']['schema'], 3)
        self.cli('sync')
        self.cli('done', 'G41.1', '-m', 'Sequence accepted')
        tracker = Tracker(self.root)
        self.assertEqual([r.cycle for r in read_journal(tracker.config.done).by_task['G41.1']], [receipt['event']['cycle']])
        self.cli('done', 'G46.1', '-m', 'Release accepted')
        result = json.loads(self.cli('prerequisites', 'sequence:a:acceptance', '--json').stdout)['data']
        self.assertTrue(result['complete'])
        self.assertTrue(result['acceptance']['accepted'])
        self.assertEqual(result['acceptance']['cycle'], receipt['event']['cycle'])
        self.cli('check', '--generated', '--strict-evidence')

    def test_inspection_distinguishes_legacy_completion_from_accepted_boundary(self):
        self.world()
        done_task(self.root, '03.01', message='Implementation')
        done_task(self.root, 'G41.1', no_message=True)
        before = managed(self.root)
        result = json.loads(self.cli('prerequisites', 'sequence:a:acceptance', '--json').stdout)['data']
        self.assertTrue(result['complete'])
        self.assertEqual(result['acceptance'], dict(state='unknown', accepted=False))
        self.assertEqual(before, managed(self.root))
