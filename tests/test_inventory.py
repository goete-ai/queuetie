"""One coherent, side-effect-free inventory of existing task identities."""
from copy import deepcopy
import json
from unittest import mock
from queuetie.catalogue import read_tasks
from queuetie.operations import change_state, initialize, add_task, done_task
from queuetie.removal import remove_tasks
from queuetie.sequence_ops import change_sequence
from queuetie.tracker import Tracker
from test_product import ProductCase
from test_workflow import CatalogueCase, task


class InventoryTests(CatalogueCase):
    def test_mixed_lifecycle_and_eligibility_states_with_no_duplicate_units(self):
        self.optional_policy('90')
        self.catalogue(task('01.01', done=True), task('01.02'), task('01.03', requires=['01.02']),
                       task('02.01', unit='pair'), task('02.02', unit='pair'), task('03.01'), task('90.01'))
        change_state(self.root, 'select', ident='02.01', reason='Independent unit first')
        change_state(self.root, 'defer', ident='03.01', reason='Wait for review')
        change_sequence(self.root, 'add', 'delivery', title='Delivery', items=['01.01', '01.02', '01.03'])
        before = self.snapshot()
        tracker = self.tracker()
        report = tracker.inventory()
        rows = {r['task']: r for r in report['items']}
        self.assertEqual(report['totals'], {'pending': 6, 'done': 1, 'removed': 0})
        self.assertEqual(report['total'], 7)
        self.assertEqual([r['status'] for r in rows.values()], ['done', 'ready', 'blocked', 'active', 'active', 'deferred', 'excluded'])
        self.assertEqual(rows['03.01']['state'], 'pending')
        self.assertTrue(rows['03.01']['prerequisite_ready'])
        self.assertFalse(rows['03.01']['selectable'])
        self.assertEqual(rows['01.02']['sequence'], 'delivery')
        self.assertFalse(rows['90.01']['enabled'])
        self.assertEqual(report, tracker.inventory())
        self.assertEqual(before, self.snapshot())

    def test_archives_retain_metadata_unicode_and_historical_completion(self):
        self.catalogue(task('01.01', done=True), task('01.02'), task('02.01', priority=5))
        path = self.root / 'TASKS.md'
        path.write_bytes(path.read_bytes().replace(b'Deliver capability 02.01', 'Archive café 東京'.encode()).replace(b'\n', b'\r\n'))
        remove_tasks(self.root, ['01.01', '02.01'], allow_done=True)
        before = self.snapshot()
        tracker = self.tracker()
        rows = {r['task']: r for r in tracker.inventory()['items']}
        self.assertEqual(rows['02.01']['title'], 'Archive café 東京')
        self.assertEqual(rows['02.01']['priority'], 5)
        self.assertIn('accepted capability', rows['02.01']['description'])
        self.assertTrue(rows['01.01']['complete'])
        self.assertIsNone(rows['01.01']['current_complete'])
        self.assertFalse(rows['01.01']['selectable'])
        self.assertEqual(rows['01.01']['state'], 'removed')
        self.assertEqual(rows['01.01']['archive']['at_commit'], tracker.head)
        self.assertEqual(tracker.inventory()['totals'], {'pending': 1, 'done': 0, 'removed': 2})
        self.assertEqual([r['tasks'] for r in tracker.plan()['forecast']], [['01.02']])
        self.assertEqual(before, self.snapshot())

    def test_catalogue_order_not_priority_then_archive_time_and_natural_id(self):
        self.catalogue(task('01.20', priority=9), task('01.10'), task('01.02'), task('01.03', priority=0))
        from datetime import datetime, timezone
        # Real archive operations at controlled times retain valid lifecycle receipts.
        with mock.patch('queuetie.removal.datetime') as clock:
            clock.now.return_value = datetime(2026, 1, 1, tzinfo=timezone.utc)
            remove_tasks(self.root, ['01.10', '01.02'])
        report = self.tracker().inventory()
        self.assertEqual([r['task'] for r in report['items']], ['01.20', '01.03', '01.02', '01.10'])
        # Restoring/removing the older ID later moves it behind the earlier archive.
        from queuetie.lifecycle import restore_task
        restore_task(self.root, '01.02')
        with mock.patch('queuetie.removal.datetime') as clock:
            clock.now.return_value = datetime(2026, 2, 1, tzinfo=timezone.utc)
            remove_tasks(self.root, ['01.02'])
        self.assertEqual([r['task'] for r in self.tracker().inventory()['items']], ['01.20', '01.03', '01.10', '01.02'])

    def test_inventory_and_status_share_rows_without_reparsing_catalogue_or_archives(self):
        self.catalogue(task('01.01'), task('01.02'))
        remove_tasks(self.root, ['01.02'])
        tracker = self.tracker()
        with mock.patch('queuetie.tracker.read_tasks', side_effect=AssertionError('unexpected reparse')):
            result = tracker.inventory()
            for row in result['items']:
                self.assertEqual(row, {k:v for k,v in tracker.status(row['task']).items() if k != 'unit_model'})

    def test_inventory_rows_do_not_alias_snapshot_metadata_edges_or_archives(self):
        self.catalogue(task('01.01'), task('01.02', requires=['01.01']), task('01.03'))
        remove_tasks(self.root, ['01.03'])
        from queuetie.api import Project
        project = Project(self.root)
        project.command('edit_task', dict(ident='01.01', changes={'labels': ['retained']}))
        project.command('claim_task', dict(ident='01.01', claimant='reader-test'))
        project.command('defer', dict(ident='01.02', indefinite=True, reason='Detached wait'))
        tracker = self.tracker()
        before = deepcopy(tracker.inventory())
        def poison(value):
            if isinstance(value, dict):
                for child in list(value.values()):
                    poison(child)
                value['foreign'] = 'caller mutation'
            elif isinstance(value, list):
                for child in list(value):
                    poison(child)
                value.append('caller mutation')
        poison(tracker.inventory())
        self.assertEqual(tracker.inventory(), before)

    def test_completed_joint_member_is_not_active_or_deferred_with_pending_partner(self):
        self.catalogue(task('01.01', done=True, unit='pair'), task('01.02', unit='pair'))
        change_state(self.root, 'select', ident='01.02')
        rows = self.tracker().inventory()['items']
        self.assertFalse(rows[0]['active'])
        self.assertFalse(rows[0]['deferred'])
        self.assertFalse(rows[0]['prerequisite_ready'])
        self.assertTrue(rows[1]['active'])

    def test_optional_inclusion_changes_eligibility_not_inventory_membership(self):
        self.optional_policy('90')
        self.catalogue(task('01.01'), task('90.01'))
        excluded = self.tracker().inventory()
        included = self.tracker(include_optional=True).inventory()
        self.assertEqual(excluded['totals'], included['totals'])
        self.assertEqual(excluded['items'][1]['status'], 'excluded')
        self.assertEqual(included['items'][1]['status'], 'ready')
        self.assertTrue(included['items'][1]['optional'])

    def test_snapshot_does_not_follow_subsequent_catalogue_edits(self):
        self.catalogue(task('01.01'))
        tracker = self.tracker()
        report = tracker.inventory()
        self.complete('01.01')
        self.assertEqual(tracker.inventory(), report)
        self.assertEqual(self.tracker().inventory()['totals']['done'], 1)


class InventoryCLITests(ProductCase):
    def test_empty_inventory_and_summary_are_distinct_and_read_only_without_lock(self):
        initialize(self.root)
        (self.root / '.task-state.lock').unlink()
        before = self.files()
        report = json.loads(self.cli('status', '--all', '--json').stdout)['data']
        self.assertEqual(report['items'], [])
        self.assertEqual((report['total'], report['matched'], report['displayed']), (0, 0, 0))
        self.assertIsNone(report['next_offset'])
        self.assertIn('No matching tasks.', self.cli('status', '--all').stdout)
        self.assertNotIn('items', json.loads(self.cli('status', '--json').stdout)['data'])
        self.assertFalse((self.root / '.task-state.lock').exists())
        self.assertEqual(before, self.files())

    def test_human_and_json_inventory_include_all_states_with_exact_totals(self):
        self.setup_tasks()
        add_task(self.root, '02.01', title='Archived café')
        done_task(self.root, '01.01', no_message=True)
        remove_tasks(self.root, ['02.01'])
        before = self.files()
        result = json.loads(self.cli('status', '--all', '--json').stdout)['data']
        self.assertEqual(result, Tracker(self.root).inventory())
        human = self.cli('status', '--all').stdout
        for text in ('3 displayed / 3 matched / 3 total', 'First', 'Second', 'Archived café', 'removed', 'pending', 'done'):
            self.assertIn(text, human)
        self.assertEqual(before, self.files())

    def test_inventory_cannot_be_combined_with_single_item_or_sequence_modes(self):
        self.setup_tasks()
        before = self.files()
        for flags in [('01.01',), ('--sequence',), ('--context',), ('--history',), ('--impact',)]:
            self.cli('status', '--all', *flags, expected=2)
        self.assertEqual(before, self.files())
