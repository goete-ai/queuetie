"""24.05: real CLI inventories, truthful overview, safe reasons and reading views."""
from copy import deepcopy
import html
from unittest import mock

from disposition_storage_support import forbid_providers, store
from queuetie.disposition_operations import transition_tasks
from queuetie.model_presentation import diagnostic_text
from queuetie.operations import change_state, done_task, initialize
from queuetie.removal import remove_tasks
from queuetie.sequence_ops import change_sequence
from queuetie.shell_completion import suggest
from queuetie.tracker import Tracker
from test_native_workflow import NativeCase


class DispositionInspectionCLITests(NativeCase):
    def fixture(self):
        self.views()
        self.add('01.01', title='First parent', aliases=['first-parent'])
        self.add('02.01', title='Second parent', aliases=['second-parent'])
        for ident, parent, provider, label in (
            ('01.02', '01.01', 'example', 'red'),
            ('01.03', '01.01', 'example', 'red'),
            ('01.04', '01.01', 'other', 'blue'),
            ('02.02', '02.01', 'example', 'red'),
        ):
            self.add(ident, title='Retained ' + ident, parent=parent, labels=[label],
                     model_override={'provider': provider, 'spec': 'Exact café request'})
        self.add('03.01', title='Implemented')
        self.add('90.01', title='Archived decision', labels=['red'],
                 model_override={'provider': 'example', 'spec': 'Old exact request'})
        done_task(self.root, '03.01', message='Actual successful result.')
        transition_tasks(self.root, ['01.02', '01.04', '02.02'], 'unplanned', reason='Await explicit review.')
        transition_tasks(self.root, ['01.03', '90.01'], 'rejected', reason='Retain this decision.')
        remove_tasks(self.root, ['90.01'])
        return Tracker(self.root)

    def test_repeatable_filters_compose_and_paginate_after_full_counts(self):
        tracker = self.fixture()
        before = self.files()
        flags = ('--disposition', 'unplanned', '--disposition', 'rejected',
                 '--parent', 'first-parent', '--parent', 'second-parent',
                 '--label', 'red', '--model-provider', 'example', '--state', 'pending',
                 '--sort', 'id', '--limit', '1')
        with forbid_providers():
            row = self.cli('status', *flags, '--offset', '1')
            following = self.cli('status', *flags, '--offset', '2')
        self.assertEqual([item['task'] for item in row['items']], ['01.03'])
        self.assertEqual([item['task'] for item in following['items']], ['02.02'])
        self.assertEqual((row['total'], row['matched'], row['displayed']), (8, 3, 1))
        self.assertEqual(row['next_offset'], 2)
        self.assertIsNone(following['next_offset'])
        self.assertEqual(row['filters']['parents'], ['01.01', '02.01'])
        self.assertEqual(set(row['filters']['dispositions']), {'unplanned', 'rejected'})
        self.assertEqual(row['disposition_counts'], {'planned': 3, 'unplanned': 3, 'rejected': 1})
        self.assertEqual(row['removed_disposition_counts'], {'planned': 0, 'unplanned': 0, 'rejected': 1})
        self.assertEqual(row['matched_disposition_counts'], {'planned': 0, 'unplanned': 2, 'rejected': 1})
        self.assertEqual(row['matched_removed_disposition_counts'], {'planned': 0, 'unplanned': 0, 'rejected': 0})
        self.assertEqual(tracker.plan(), Tracker(self.root).plan())
        self.assertEqual(before, self.files())

    def test_overview_live_inventory_and_archived_register_stay_distinct(self):
        self.fixture()
        summary = self.cli('status')
        self.assertEqual(summary['disposition_counts'], {'planned': 3, 'unplanned': 3, 'rejected': 1})
        self.assertEqual(summary['tasks'], sum(summary['disposition_counts'].values()))
        self.assertEqual(summary['review_count'], 3)
        self.assertEqual(summary['rejected_count'], 1)
        self.assertEqual(summary['planned_pending_tasks'], 2)
        self.assertEqual([r['task'] for r in summary['review']], ['01.02', '01.04', '02.02'])
        self.assertEqual([r['task'] for r in summary['rejected']], ['01.03'])
        all_rejected = self.cli('status', '--disposition', 'rejected')
        self.assertEqual([r['task'] for r in all_rejected['items']], ['01.03', '90.01'])
        self.assertEqual(all_rejected['items'][1]['state'], 'removed')
        live = self.cli('status', '--disposition', 'rejected', '--state', 'pending', '--state', 'done')
        self.assertEqual([r['task'] for r in live['items']], ['01.03'])
        human = self.cli('status', json_mode=False)
        self.assertIn('Unplanned review (3):', human)
        self.assertIn('Rejected decisions (1):', human)
        self.assertIn('status --disposition unplanned --state pending --state done', human)
        self.assertIn('status --disposition rejected --state pending --state done', human)
        self.assertNotIn('90.01', human)

    def test_empty_and_all_planned_counts_include_gates_not_sequence_containers(self):
        initialize(self.root)
        self.assertEqual(self.cli('status')['disposition_counts'], {'planned': 0, 'unplanned': 0, 'rejected': 0})
        self.add('01.01')
        self.add('G01.1')
        change_sequence(self.root, 'add', 'delivery', title='Delivery', items=['01.01', 'G01.1'])
        report = self.cli('status')
        self.assertEqual(report['disposition_counts'], {'planned': 2, 'unplanned': 0, 'rejected': 0})
        self.assertEqual(report['planned_pending_tasks'], 2)
        self.assertEqual(report['review'], [])
        self.assertEqual(report['rejected'], [])
        self.assertIn('2 planned; 0 unplanned; 0 rejected', self.cli('status', json_mode=False))
        self.assertIn('2 planned; 0 unplanned; 0 rejected', Tracker(self.root).markdown())

    def test_filter_errors_are_atomic_and_do_not_accept_item_view_modes(self):
        self.fixture()
        before = self.files()
        for flags in (('--disposition', 'unknown'), ('--disposition', 'Unplanned'),
                      ('--parent', '99.99'), ('01.02', '--disposition', 'unplanned'),
                      ('--tree', '--parent', '01.01'), ('--sequence', '--disposition', 'planned'),
                      ('--history', '--disposition', 'rejected'), ('--context', '--parent', '01.01')):
            with self.subTest(flags=flags):
                self.cli('status', *flags, code=2)
        self.assertEqual(before, self.files())

    def test_safe_current_reason_and_all_prior_reasons_survive_reconsideration(self):
        self.views()
        title = 'Idea café\u202e[title](ignored)'
        self.add('02.01', title='Organizational parent')
        self.add('01.01', title=title, parent='02.01')
        reasons = ['First café\x1b[31m\u202e decision', 'Amended \u0085reason\nsecond line',
                   'Reconsider\n## Fake heading\n<script>bad</script>\u202e']
        transition_tasks(self.root, ['01.01'], 'rejected', reason=reasons[0])
        transition_tasks(self.root, ['01.01'], 'rejected', reason=reasons[1], amend_reason=True)
        transition_tasks(self.root, ['01.01'], 'unplanned', reason=reasons[2])
        before = self.files()
        with forbid_providers():
            history = self.cli('status', '01.01', '--history')
            self.assertEqual([r['reason'] for r in history['planning_history']], reasons)
            self.assertEqual(history['planning_decision']['reason'], reasons[-1])
            self.assertEqual(history['title'], title)
            human = self.cli('status', '01.01', '--history', json_mode=False)
            for reason in reasons:
                self.assertIn(diagnostic_text(reason), human)
            self.assertIn('recorded append order; not completion evidence', human)
            for flags in (('01.01',), ('01.01', '--context'), ('--tree',),
                          ('--disposition', 'unplanned'), ()):
                text = self.cli('status', *flags, json_mode=False)
                for control in ('\x1b', '\u202e', '\u0085'):
                    self.assertNotIn(control, text)
        for filename in ('TODO.md', '.queuetie/QUEUE.md'):
            text = (self.root / filename).read_text()
            self.assertIn('Planning reason:', text)
            self.assertIn('Not completion evidence.', text)
            self.assertNotIn('\n## Fake heading\n', text)
            self.assertNotIn('<script>', text)
            self.assertNotIn('\u202e', text)
            self.assertIn(diagnostic_text(reasons[-1]), html.unescape(text))
        self.assertEqual(before, self.files())

    def test_legacy_completed_view_escapes_retained_offplan_title_and_keeps_success(self):
        self.views()
        self.add('01.01', title='Past idea\u202e[not a link](ignored)')
        done_task(self.root, '01.01', message='Original success stays in the journal.')
        journal = (self.root / 'COMPLETIONS.md').read_bytes()
        store(self.root, 'unplanned')
        change_state(self.root, 'sync')
        completed = (self.root / 'DONE.md').read_text()
        self.assertNotIn('\u202e', completed)
        self.assertIn('<code>', completed)
        self.assertIn('Planning disposition: unplanned. Lifecycle: done.', completed)
        self.assertIn('Original success stays in the journal.', completed)
        self.assertEqual((self.root / 'COMPLETIONS.md').read_bytes(), journal)

    def test_unknown_legacy_rationale_is_explicit_without_fabricated_decisions(self):
        self.views()
        self.add('01.01')
        store(self.root, 'rejected')
        change_state(self.root, 'sync')
        before = self.files()
        for flags in (('01.01',), ('01.01', '--context'), ('01.01', '--history')):
            with self.subTest(flags=flags):
                row = self.cli('status', *flags)
                self.assertIsNone(row['planning_decision'])
                self.assertIn('unknown; no recorded planning decision', self.cli('status', *flags, json_mode=False))
        self.assertEqual(self.cli('status', '01.01', '--history')['planning_history'], [])
        self.assertIn('unknown; no recorded planning decision', (self.root / 'TODO.md').read_text())
        self.assertEqual(before, self.files())

    def test_tree_context_sequence_and_removed_history_render_independent_axes(self):
        self.fixture()
        self.add('G01.1')
        change_sequence(self.root, 'add', 'delivery', title='Delivery', items=['01.01', 'G01.1'])
        for flags in (('01.02',), ('01.02', '--context'), ('--tree',), ('--sequence', 'delivery')):
            with self.subTest(flags=flags):
                human = self.cli('status', *flags, json_mode=False)
                self.assertIn('disposition', human.lower())
        archived = self.cli('status', '90.01', '--history')
        self.assertEqual(archived['disposition'], 'rejected')
        self.assertFalse(archived['live'])
        self.assertEqual(archived['planning_decision']['reason'], 'Retain this decision.')
        removed = next(e for e in archived['history'] if e['operation'] == 'remove')
        self.assertEqual(removed['disposition'], 'rejected')
        human = self.cli('status', '90.01', '--history', json_mode=False)
        self.assertIn('rejected (captured archive)', human)
        self.assertIn('Captured planning disposition: rejected', human)

    def test_id_only_streams_and_forecast_do_not_gain_inventory_fields(self):
        self.fixture()
        before = deepcopy(Tracker(self.root).plan())
        self.assertEqual(self.cli('next', '--id', json_mode=False), '01.01\n')
        self.assertEqual(self.cli('plan', '--id', json_mode=False), '01.01\n')
        self.cli('status', '--disposition', 'unplanned', '--parent', '01.01')
        self.assertEqual(Tracker(self.root).plan(), before)
        self.assertNotIn('disposition_counts', before)
        self.assertNotIn('planning_decision', before)

    def test_completion_discovers_static_values_and_repeated_parent_filters_readonly(self):
        self.fixture()
        before = self.files()
        with mock.patch('queuetie.shell_completion.Tracker', side_effect=AssertionError('unexpected project read')):
            self.assertEqual(suggest(['status', '--disposition', '']), ['planned', 'unplanned', 'rejected'])
            self.assertEqual(suggest(['status', '--disposition=un']), ['--disposition=unplanned'])
        words = ['--root', str(self.root), 'status']
        candidates = suggest([*words, '--parent', ''])
        self.assertIn('01.01', candidates)
        self.assertIn('90.01', candidates)
        self.assertNotIn('01.01', suggest([*words, '--parent', '01.01', '--parent', '']))
        self.assertEqual(suggest([*words, '--disposition', 'unplanned', '']), [])
        self.assertNotIn('--disposition', suggest([*words, '--sequence', '--']))
        self.assertEqual(before, self.files())
