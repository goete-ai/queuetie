"""44.10: `plan --exclude-model` leaves out exact requests without changing anything else."""
import json

from queuetie.api import Project
from queuetie.errors import TaskError
from queuetie.operations import add_task, change_state, done_task, initialize
from queuetie.tracker import Tracker
from test_product import ProductCase

A = {'provider': 'codex', 'spec': '{"model":"astra"}'}
B = {'provider': 'codex', 'spec': '{"model":"sol"}'}
EXCLUDE_A = ['--exclude-model', A['provider'], A['spec']]


class PlanModelExclusionTests(ProductCase):
    def setUp(self):
        super().setUp()
        initialize(self.root)
        add_task(self.root, '01.01', title='Needs A', model_override=A)
        add_task(self.root, '01.02', title='Needs A later', requires=('01.01',))
        add_task(self.root, '01.03', title='Needs B', model_override=B)
        add_task(self.root, '01.04', title='Delegates')

    def plan(self, *args, expected=0):
        return json.loads(self.cli('plan', *args, '--json', expected=expected).stdout)['data']

    def units(self, data):
        return [row['unit'] for row in data['forecast']]

    def test_leaves_out_the_exact_request_and_what_depends_on_it(self):
        self.assertEqual(self.units(self.plan('--next', '9')), ['01.01', '01.02', '01.03', '01.04'])
        data = self.plan('--next', '9', *EXCLUDE_A)
        self.assertEqual(self.units(data), ['01.03', '01.04'])
        self.assertEqual(data['pending_tasks'], 4)
        self.assertEqual(data['after_forecast'], 'all ready work excluded by model')
        self.assertEqual(data['model_exclusions'],
                         {'requests': [A], 'pending_units': 1, 'ready_units': ['01.01']})

    def test_similar_requests_do_not_match(self):
        for provider, spec in (('claude', A['spec']), (A['provider'], A['spec'] + ' ')):
            data = self.plan('--next', '9', '--exclude-model', provider, spec)
            self.assertEqual(self.units(data)[0], '01.01')
            self.assertEqual(data['model_exclusions']['pending_units'], 0)

    def test_repeats_and_ready_list(self):
        rows = self.plan('--ready', *EXCLUDE_A, '--exclude-model', B['provider'], B['spec'])
        self.assertEqual([row['unit'] for row in rows], ['01.04'])
        self.assertEqual([row['unit'] for row in self.plan('--ready')], ['01.01', '01.03', '01.04'])

    def test_a_blocked_excluded_unit_is_counted_but_not_ready(self):
        add_task(self.root, '01.05', title='Later A', requires=('01.04',), model_override=A)
        data = self.plan('--next', '9', *EXCLUDE_A)
        self.assertEqual(self.units(data), ['01.03', '01.04'])
        self.assertEqual(data['model_exclusions']['pending_units'], 2)
        self.assertEqual(data['model_exclusions']['ready_units'], ['01.01'])

    def test_a_joint_unit_is_excluded_by_any_member(self):
        add_task(self.root, '02.01', title='Joint A', unit='pair', model_override=A)
        add_task(self.root, '02.02', title='Joint other', unit='pair')
        self.assertEqual(self.units(self.plan('--next', '9', *EXCLUDE_A)), ['01.03', '01.04'])

    def test_id_prints_the_best_runnable_work(self):
        self.assertEqual(self.cli('plan', '--id', *EXCLUDE_A).stdout.strip(), '01.03')

    def test_id_exits_3_when_only_excluded_work_remains(self):
        for ident in ('01.03', '01.04'):
            done_task(self.root, ident, message=f'Finished {ident}.')
        result = self.cli('plan', '--id', *EXCLUDE_A, expected=3)
        self.assertEqual(result.stdout, '')
        self.assertIn('all ready work excluded by model', result.stderr)
        data = json.loads(self.cli('plan', '--id', *EXCLUDE_A, '--json', expected=3).stdout)['data']
        self.assertEqual(data['forecast'], [])
        self.assertEqual(data['pending_tasks'], 2)

    def test_the_current_selection_is_reported_but_not_recommended(self):
        change_state(self.root, 'select', ident='01.01')
        data = self.plan('--next', '9', *EXCLUDE_A)
        self.assertEqual(data['current']['task'], '01.01')
        self.assertEqual(self.units(data), ['01.03', '01.04'])

    def test_deferred_candidates_respect_the_filter(self):
        change_state(self.root, 'defer', ident='01.01', reason='Later.', indefinite=True)
        data = self.plan('--next', '9', *EXCLUDE_A)
        self.assertEqual(self.units(data), ['01.03', '01.04'])

    def test_changes_nothing_and_output_without_it_is_unchanged(self):
        before = self.files()
        without = self.cli('plan', '--next', '9', '--json').stdout
        self.assertNotIn('model_exclusions', without)
        self.cli('plan', '--next', '9', *EXCLUDE_A)
        self.cli('plan', '--ready', *EXCLUDE_A)
        self.assertEqual(self.files(), before)
        self.assertEqual(self.cli('plan', '--next', '9', '--json').stdout, without)

    def test_human_output_names_the_exclusion(self):
        output = self.cli('plan', '--next', '9', *EXCLUDE_A).stdout
        self.assertIn('Excluded by model request: 1 pending unit(s), 1 ready now.', output)
        self.assertNotIn('01.01 —', output.split('Deferrals:')[0].split('Recommended')[1])

    def test_ready_explains_an_empty_filtered_list(self):
        for ident in ('01.03', '01.04'):
            done_task(self.root, ident, message=f'Finished {ident}.')
        self.assertIn('without an excluded model request', self.cli('plan', '--ready', *EXCLUDE_A).stdout)

    def test_python_api_matches_the_cli(self):
        pair = (A['provider'], A['spec'])
        snapshot = Project(self.root).capture()
        self.assertEqual(snapshot.plan(9, exclude_models=[pair]).data, self.plan('--next', '9', *EXCLUDE_A))
        self.assertEqual(snapshot.ready_units(exclude_models=[pair]).data, self.plan('--ready', *EXCLUDE_A))

    def test_malformed_pairs_are_refused(self):
        for bad in ([('codex',)], [('', 'x')], [('codex', 1)], ['codex']):
            with self.assertRaises(TaskError):
                Tracker(self.root).plan(1, exclude_models=bad)
        self.cli('plan', '--exclude-model', 'codex', expected=2)
        self.cli('plan', '--exclude-model', '', 'x', expected=2)
