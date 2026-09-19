"""Literal inventory search, filters and deterministic pagination through status."""
from copy import deepcopy
import json
from queuetie.errors import TaskError
from queuetie.inventory import task_id_key
from queuetie.operations import add_task, done_task, initialize
from queuetie.removal import remove_tasks
from queuetie.tracker import Tracker
from test_product import ProductCase


class DiscoveryTests(ProductCase):
    def populate(self):
        initialize(self.root, optional_groups=['90'])
        for ident, title, description, priority in [
            ('01.10', 'Straße CAFÉ [.*]', 'First description', 5),
            ('01.02', 'Parser repairs', 'Focus repaint with cafe\u0301; 東京', 5),
            ('01.03', 'Other pending', 'Literal [.*] only', 10),
            ('02.01', 'Completed parser', 'Earlier focus repaint', 10),
            ('03.01', 'Removed parser', 'Archived CAFÉ phrase', 15),
            ('03.02', 'Retired complete', 'Preserved decision', 20),
            ('90.01', 'Optional parser', 'Future search opportunity', 0),
        ]:
            add_task(self.root, ident, title=title, description=description, priority=priority)
        for ident in ('02.01', '03.02'):
            done_task(self.root, ident, message='History-only unicorn phrase')
        remove_tasks(self.root, ['03.01', '03.02'], allow_done=True)
        return Tracker(self.root)

    def report(self, *args):
        return json.loads(self.cli('status', *args, '--json').stdout)['data']

    def ids(self, report):
        return [r['task'] for r in report['items']]

    def test_search_casefolds_and_normalizes_unicode_but_does_not_strip_accents(self):
        self.populate()
        for query, expected in [('STRASSE', ['01.10']), ('café', ['01.10', '01.02', '03.01']),
                                ('CAFE\u0301', ['01.10', '01.02', '03.01']), ('東京', ['01.02']),
                                ('CAFE', []), ('focus REPAINT', ['01.02', '02.01'])]:
            with self.subTest(query=query):
                self.assertEqual(self.ids(self.report('--search', query)), expected)

    def test_search_is_literal_and_does_not_include_metadata_or_journal(self):
        self.populate()
        for query, expected in [('[.*]', ['01.10', '01.03']), ('^Parser', []),
                                ('priority', []), ('History-only unicorn', []), ('01.10', [])]:
            self.assertEqual(self.ids(self.report('--search', query)), expected)

    def test_search_matches_title_or_description_without_fusing_fields(self):
        initialize(self.root)
        add_task(self.root, '01.01', title='Ending word', description='starting word')
        self.assertEqual(self.ids(self.report('--search', 'word starting')), [])
        self.assertEqual(self.ids(self.report('--search', 'starting word')), ['01.01'])

    def test_lifecycle_filters_distinguish_done_from_removed_complete(self):
        self.populate()
        self.assertEqual(self.ids(self.report('--state', 'done')), ['02.01'])
        self.assertEqual(self.ids(self.report('--state', 'removed')), ['03.01', '03.02'])
        self.assertEqual(self.ids(self.report('--state', 'pending')), ['01.10', '01.02', '01.03', '90.01'])
        removed = self.report('--state', 'removed')['items'][1]
        self.assertTrue(removed['complete'])
        self.assertIsNone(removed['current_complete'])

    def test_or_within_categories_and_and_between_categories(self):
        self.populate()
        self.assertEqual(self.ids(self.report('--state', 'pending', '--state', 'done', '--group', '01', '--group', '02',
                                              '--search', 'parser', '--max-priority', '10')), ['01.02', '02.01'])
        self.assertEqual(self.ids(self.report('--state', 'done', '--state', 'done', '--group', '01')), [])
        self.assertEqual(self.report('--state', 'done', '--state', 'done')['filters']['states'], ['done'])

    def test_inclusive_priority_bounds_and_optional_existence(self):
        self.populate()
        self.assertEqual(self.ids(self.report('--min-priority', '5', '--max-priority', '10')), ['01.10', '01.02', '01.03', '02.01'])
        for flags in [(), ('--include-optional',)]:
            report = self.report('--max-priority', '0', *flags)
            self.assertEqual(self.ids(report), ['90.01'])
            self.assertEqual(report['items'][0]['enabled'], bool(flags))

    def test_sort_choices_and_ties_are_deterministic(self):
        self.populate()
        self.assertEqual(self.ids(self.report('--sort', 'id')), ['01.02', '01.03', '01.10', '02.01', '03.01', '03.02', '90.01'])
        self.assertEqual(self.ids(self.report('--sort', 'priority'))[:3], ['90.01', '01.10', '01.02'])
        initialize(self.root / 'ties')
        for ident, title in [('01.10', 'café'), ('01.02', 'CAFE\u0301'), ('01.03', 'another')]:
            add_task(self.root / 'ties', ident, title=title)
        result = self.report('--sort', 'title', '--root', str(self.root / 'ties'))
        self.assertEqual(self.ids(result), ['01.03', '01.10', '01.02'])

    def test_natural_id_sort_preserves_leading_zero_identity_and_arbitrary_precision(self):
        ids = ['G01.2', '01.10', '01.2.1', '01.02', '01.2', '02.1', '01.99999999999999999999', '01.01']
        self.assertEqual(sorted(ids, key=task_id_key), ['01.01', '01.02', '01.2', '01.2.1', '01.10', '01.99999999999999999999', 'G01.2', '02.1'])
        self.assertLess(task_id_key('01.' + '9' * 5000), task_id_key('01.1' + '0' * 5000))

    def test_filter_sort_then_slice_reports_total_matched_and_next_offset(self):
        self.populate()
        first = self.report('--search', 'parser', '--sort', 'priority', '--limit', '2')
        self.assertEqual(self.ids(first), ['90.01', '01.02'])
        self.assertEqual((first['total'], first['matched'], first['displayed'], first['next_offset']), (7, 4, 2, 2))
        second = self.report('--search', 'parser', '--sort', 'priority', '--limit', '2', '--offset', str(first['next_offset']))
        self.assertEqual(self.ids(second), ['02.01', '03.01'])
        self.assertIsNone(second['next_offset'])
        self.assertEqual(second['totals'], {'pending': 4, 'done': 1, 'removed': 2})
        self.assertEqual(self.ids(first) + self.ids(second), self.ids(self.report('--search', 'parser', '--sort', 'priority')))

    def test_exhausted_pages_unknown_phrase_and_empty_known_group_are_successful(self):
        self.populate()
        for flags, matched in [(('--all', '--offset', '99'), 7), (('--search', 'no such phrase'), 0),
                               (('--group', '03', '--state', 'pending'), 0)]:
            row = self.report(*flags)
            self.assertEqual((row['matched'], row['displayed']), (matched, 0))
            self.assertIsNone(row['next_offset'])
            self.assertIn('No matching tasks.', self.cli('status', *flags).stdout)

    def test_human_pagination_and_json_options_on_either_side(self):
        self.populate()
        human = self.cli('status', '--search', 'parser', '--limit', '1').stdout
        self.assertIn('1 displayed / 4 matched / 7 total', human)
        self.assertIn('--offset 1', human)
        self.assertIn('Parser repairs', human)
        self.assertEqual(self.report('--state', 'removed'), json.loads(self.cli('--json', 'status', '--state', 'removed').stdout)['data'])

    def test_unknown_group_and_bad_values_fail_without_writes(self):
        self.populate()
        before = self.files()
        invalid = [('group', '99'), ('group', '1'), ('group', '٠١'), ('state', 'blocked'),
                   ('limit', '0'), ('limit', '-1'), ('limit', 'abc'), ('offset', '-1'),
                   ('sort', 'random'), ('min-priority', '-1'), ('max-priority', '-1'), ('search', ''), ('search', ' \n')]
        for flag, value in invalid:
            self.cli('status', '--' + flag, value, expected=2)
        self.cli('status', '--min-priority', '10', '--max-priority', '1', expected=2)
        self.assertEqual(before, self.files())

    def test_inventory_flags_reject_individual_or_sequence_views_without_dropped_options(self):
        self.populate()
        before = self.files()
        for flags in [('--limit', '1'), ('--offset', '0'), ('--search', 'parser'), ('--sort', 'id'),
                      ('--group', '01'), ('--state', 'done'), ('--min-priority', '0'), ('--max-priority', '5')]:
            for view in [('01.02',), ('--sequence',), ('01.02', '--context'), ('01.02', '--history'), ('01.02', '--impact')]:
                self.cli('status', *view, *flags, expected=2)
        self.assertEqual(before, self.files())

    def test_python_filters_validate_types_and_detach_result_filter_lists(self):
        tracker = self.populate()
        for args in [dict(search=1), dict(states='done'), dict(states=['active']), dict(groups=None), dict(groups=['99']),
                     dict(groups=[1]), dict(limit=True), dict(offset=True), dict(min_priority=True), dict(max_priority=1.5),
                     dict(sort=[]), dict(states=[{}]), dict(min_priority=5, max_priority=1)]:
            with self.subTest(args=args), self.assertRaises(TaskError):
                tracker.inventory(**args)
        groups = ['01']; states = ['pending']
        result = tracker.inventory(groups=groups, states=states)
        groups.append('02'); states.append('done')
        self.assertEqual(result['filters']['groups'], ['01'])
        self.assertEqual(result['filters']['states'], ['pending'])

    def test_queries_do_not_modify_inputs_or_planner_and_repeated_calls_are_identical(self):
        tracker = self.populate()
        before = self.files()
        plan = deepcopy(tracker.plan())
        kwargs = dict(search='parser', groups=['01', '02', '03', '90'], sort='id', limit=2, offset=1)
        self.assertEqual(tracker.inventory(**kwargs), tracker.inventory(**kwargs))
        self.report('--all', '--search', 'parser', '--limit', '2')
        self.assertEqual(tracker.plan(), plan)
        self.assertEqual(Tracker(self.root).plan(), plan)
        self.assertEqual(self.files(), before)
