"""26.03 live review membership, bounded projections, and snapshot boundaries."""
from copy import deepcopy
import json
from unittest import mock

from disposition_storage_support import PAIR, forbid_providers, managed, store
from queuetie.cli import _summary
from queuetie.disposition_operations import transition_tasks
from queuetie.errors import TaskError
from queuetie.lifecycle import restore_task
from queuetie.notes import note_task
from queuetie.operations import initialize, change_state, done_task, edit_task
from queuetie.removal import remove_tasks
from queuetie.review import REVIEW_PAGE_SIZE
from queuetie.sequence_ops import change_sequence
from queuetie.tracker import Tracker
from test_native_workflow import NativeCase


class UnplannedReviewTests(NativeCase):
    def mixed(self):
        initialize(self.root, optional_groups=['90'])
        self.add('01.01', title='Parent', aliases=['parent'])
        self.add('02.01', title='Other parent')
        for ident, parent, labels, provider in (
            ('01.02', '01.01', ['red'], 'missing'),
            ('01.03', '01.01', ['blue'], 'other'),
            ('02.02', '02.01', ['red'], 'missing'),
            ('90.01', '01.01', ['red'], 'missing'),
        ):
            self.add(ident, title='Idea CAFÉ ' + ident, description='Raw scope 雪.',
                     disposition='unplanned', parent=parent, aliases=['idea-' + ident],
                     labels=labels, model_override=dict(provider=provider, spec='Raw request \n雪'))
        self.add('03.01', title='Rejected')
        transition_tasks(self.root, ['03.01'], 'rejected', reason='Recorded decision')
        self.add('04.01', title='Archived review', disposition='unplanned')
        remove_tasks(self.root, ['04.01'])
        return Tracker(self.root)

    def test_live_scope_excludes_removed_rejected_and_planned_but_includes_optional(self):
        tracker = self.mixed()
        before = managed(self.root)
        with forbid_providers():
            report = tracker.review()
        self.assertEqual(report['inventory_scope'], 'live-unplanned')
        self.assertEqual(report['review_count'], 4)
        self.assertEqual(report['displayed'], 4)
        self.assertEqual(report['total'], 8)
        self.assertEqual([r['task'] for r in report['items']], ['01.02', '01.03', '02.02', '90.01'])
        self.assertEqual(report['filters']['states'], ['done', 'pending'])
        self.assertEqual(report['filters']['dispositions'], ['unplanned'])
        self.assertEqual(report['matched_removed_disposition_counts'], dict(planned=0, unplanned=0, rejected=0))
        for row in report['items']:
            self.assertEqual(row['delivery_membership'], dict(group_gates=[], sequence=None))
            self.assertFalse(row['selectable'])
            self.assertFalse(row['prerequisite_ready'])
            self.assertIsNone(row['sequence'])
        self.assertEqual(managed(self.root), before)

    def test_filters_use_raw_metadata_and_complete_counts_before_pagination(self):
        tracker = self.mixed()
        with forbid_providers():
            result = tracker.review(search='cafe\u0301', parents=['parent'], labels=['RED'],
                                    providers=['missing'], has_model=True, sort='id', limit=1, offset=1)
        self.assertEqual(result['matched'], 2)
        self.assertEqual(result['review_count'], 4)
        self.assertEqual(result['disposition_counts'], dict(planned=2, unplanned=4, rejected=1))
        self.assertEqual(result['removed_disposition_counts'], dict(planned=0, unplanned=1, rejected=0))
        self.assertEqual([r['task'] for r in result['items']], ['90.01'])
        self.assertIsNone(result['next_offset'])
        self.assertEqual(result['filters']['parents'], ['01.01'])
        row = result['items'][0]
        self.assertEqual(row['description'], 'Raw scope 雪.')
        self.assertEqual(row['metadata']['aliases'], ['idea-90.01'])
        self.assertEqual(row['metadata']['model_override'], dict(provider='missing', spec='Raw request \n雪'))
        self.assertEqual(row['model_override'], row['metadata']['model_override'])

    def large(self, count=1007):
        # Native catalogue fixture: one parse/publication, not quadratic authoring
        # loops. Priority is deliberately inverse to catalogue/ID inventory order.
        lines = ['# Review catalogue', '', '## 01 — Ideas', '']
        for index in range(1, count + 1):
            ident = f'01.{index:04}'
            metadata = dict(requires=[], after=[], priority=count-index, unit=None,
                            disposition='unplanned', labels=['odd' if index % 2 else 'even'])
            lines += [f'<a id="todo-01-{index:04}"></a>', '',
                      f'- [ ] **{ident} — Idea {index:04}**', '',
                      '<!-- task: ' + json.dumps(metadata) + ' -->', '', 'Review scope.', '']
        (self.root / 'TASKS.md').write_text('\n'.join(lines), encoding='utf-8')
        initialize(self.root)
        return Tracker(self.root)

    def test_large_review_defaults_to_fifty_and_only_materializes_requested_page(self):
        from queuetie.inventory import item_record
        tracker = self.large()
        before = managed(self.root)
        with forbid_providers(), mock.patch('queuetie.inventory.item_record', wraps=item_record) as detail:
            report = tracker.review()
            self.assertEqual(detail.call_count, REVIEW_PAGE_SIZE)
        self.assertEqual((report['review_count'], report['matched'], report['displayed']), (1007, 1007, 50))
        self.assertEqual(report['next_offset'], 50)
        self.assertEqual(report['items'][0]['task'], '01.0001')
        self.assertEqual(report['items'][-1]['task'], '01.0050')
        self.assertEqual(tracker.plan()['forecast'], [])
        self.assertEqual(managed(self.root), before)

    def test_large_pages_have_no_overlap_and_end_page_retains_match_counts(self):
        tracker = self.large()
        expected = [f'01.{i:04}' for i in range(1, 1008, 2)]
        ids = []
        offset = 0
        with forbid_providers():
            while offset is not None:
                page = tracker.review(labels=['odd'], sort='id', limit=137, offset=offset)
                self.assertEqual((page['review_count'], page['matched']), (1007, 504))
                ids += [row['task'] for row in page['items']]
                offset = page['next_offset']
            empty = tracker.review(labels=['odd'], offset=10000)
        self.assertEqual(ids, expected)
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual((empty['matched'], empty['displayed'], empty['items']), (504, 0, []))
        self.assertIsNone(empty['next_offset'])
        self.assertEqual(len(tracker.review(limit=None)['items']), 1007)

    def test_review_rejects_archive_widening_and_invalid_filters_without_writes(self):
        tracker = self.mixed()
        before = managed(self.root)
        for kwargs in (dict(states=['removed']), dict(states='pending'), dict(states=[False]),
                       dict(limit=0), dict(limit=True), dict(offset=-1), dict(offset=True),
                       dict(parents=['99.99']), dict(groups=['99']), dict(search=' '),
                       dict(min_priority=2, max_priority=1), dict(providers=['missing'], has_model=False)):
            with self.subTest(kwargs=kwargs), self.assertRaises(TaskError):
                tracker.review(**kwargs)
        self.assertEqual(managed(self.root), before)

    def test_notes_and_all_raw_details_are_retained_but_review_is_not_a_completion(self):
        tracker = self.mixed()
        note_task(self.root, 'idea-01.02', message='Research observation café', request_id='review-note')
        tracker = Tracker(self.root)
        journal = tracker.file_bytes('done')
        before = managed(self.root)
        with forbid_providers():
            row = tracker.review(parents=['parent'], sort='id', limit=1)['items'][0]
            history = tracker.status('idea-01.02', history=True)
            detail = tracker.status('idea-01.02', context=True)
        self.assertEqual(row['metadata'], detail['metadata'])
        self.assertEqual(row['disposition'], 'unplanned')
        self.assertFalse(row['complete'])
        self.assertTrue(any(n.get('message', '').strip() == 'Research observation café' for n in history['history'] if n['operation'] == 'note'))
        self.assertNotIn('01.02', tracker.state['completions'])
        self.assertEqual(tracker.file_bytes('done'), journal)
        self.assertEqual(managed(self.root), before)

    def test_live_captured_completed_review_remains_review_not_ready_work(self):
        initialize(self.root)
        self.add('01.01')
        done_task(self.root, '01.01', message='Original captured implementation.')
        store(self.root, 'unplanned')
        change_state(self.root, 'sync')
        tracker = Tracker(self.root)
        row, = tracker.review()['items']
        self.assertEqual((row['state'], row['complete'], row['disposition']), ('done', True, 'unplanned'))
        self.assertFalse(row['selectable'])
        self.assertEqual(tracker.review(states=['pending'])['matched'], 0)
        self.assertEqual(tracker.review(states=['done'])['matched'], 1)
        self.assertEqual(_summary(tracker)['review_count'], 1)
        self.assertEqual(tracker.plan()['queue_status'], 'no-planned-work')
        self.assertIsNone(tracker.next_task()['task'])

    def test_explicit_planning_rejection_and_restoration_observe_live_scope(self):
        tracker = self.mixed()
        captured = deepcopy(tracker.review())
        # Public planning has explicit fresh placement. Rejection's already
        # accepted foundation API verifies projection, not the future 27 CLI.
        self.cli('disposition', '01.02', '--to', 'planned', '--group-only', '--reason', 'Fresh commitment')
        transition_tasks(self.root, ['01.03'], 'rejected', reason='Retained nonimplementation decision')
        current = Tracker(self.root)
        self.assertEqual([r['task'] for r in current.review()['items']], ['02.02', '90.01'])
        self.assertEqual(current.status('01.03')['disposition'], 'rejected')
        self.assertFalse(current.status('01.03')['complete'])
        self.assertNotIn('01.03', current.state['completions'])
        restore_task(self.root, '04.01')
        self.assertEqual(Tracker(self.root).review()['review_count'], 3)
        self.assertEqual(tracker.review(), captured)
        captured['items'][0]['metadata']['model_override']['spec'] = 'Caller edit'
        self.assertNotEqual(tracker.review(), captured)

    def test_priority_parent_and_dependency_edits_cannot_promote_review(self):
        initialize(self.root)
        self.add('01.01', title='Organizational parent')
        self.add('01.02', disposition='unplanned', labels=['review'])
        change_sequence(self.root, 'add', 'delivery', title='Delivery', items=['01.01'])
        before_events = deepcopy(Tracker(self.root).state.get('planning_events', []))
        edit_task(self.root, '01.02', changes=dict(priority=0, parent='01.01', requires=['01.01'], labels=['changed']))
        tracker = Tracker(self.root, include_optional=True)
        for _ in range(3):
            tracker.review(sort='priority')
            tracker.review(parents=['01.01'], labels=['changed'])
        self.assertEqual(tracker.state.get('planning_events', []), before_events)
        self.assertEqual(tracker.status('01.02')['metadata']['requires'], ['01.01'])
        self.assertEqual(tracker.status('01.02')['delivery_membership'], dict(group_gates=[], sequence=None))
        self.assertEqual(tracker.next_task()['task'], '01.01')
        self.assertEqual([r['tasks'] for r in tracker.plan()['forecast']], [['01.01']])

    def test_elapsed_wait_does_not_create_or_resolve_review(self):
        initialize(self.root)
        self.add('01.01')
        self.add('01.02')
        for ident in ('01.01', '01.02'):
            change_state(self.root, 'defer', ident=ident, until='2000-01-01', reason='Captured historical wait')
        # A storage-era capture may retain an off-plan wait. Inspect the same
        # native representation rather than inventing a new deferral operation.
        store(self.root, 'unplanned', ident='01.01')
        tracker = Tracker(self.root)
        before = managed(self.root)
        with forbid_providers():
            for _ in range(3):
                self.assertEqual([row['task'] for row in tracker.review()['items']], ['01.01'])
                self.assertEqual(tracker.next_task()['task'], '01.02')
                self.assertEqual([r['tasks'] for r in tracker.plan()['forecast']], [['01.02']])
        self.assertEqual(tracker.tasks['01.01'].disposition, 'unplanned')
        self.assertEqual(tracker.tasks['01.02'].disposition, 'planned')
        self.assertEqual(managed(self.root), before)
