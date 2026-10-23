"""44.02: optional label-selected scheduling policy with bands, weighted categories and a completion window.

Six performance tasks at priority 98 and six feature tasks at priority 100 are
always eligible. Weights 1:2 must interleave them over actual completions,
although priority alone would put every performance task first. 03.01 is an
urgent fix (priority 20) and 03.02 matches no rule (fallback `other`).
"""
import json
from unittest import mock

from queuetie import completion, state_storage
from queuetie.api import Project
from queuetie.config import Config
from queuetie.errors import TaskError
from queuetie.lifecycle import reopen_task
from queuetie.operations import add_task, change_state, done_task, edit_task, initialize
from queuetie.scheduling import INVALID_WINDOW, classify, rule_warnings, validate_settings
from queuetie.sequence_ops import change_sequence
from queuetie.tracker import Tracker
from queuetie.validation import check_project
from test_product import ProductCase

POLICY = '''
[planning]
fallback = "other"
window = 12

[[planning.bands]]
name = "urgent"
max_priority = 50

[[planning.bands]]
name = "normal"

[[planning.categories]]
name = "performance"
weight = 1

[[planning.categories]]
name = "feature"
weight = 2

[[planning.categories]]
name = "other"
weight = 1

[[planning.rules]]
category = "performance"
any = ["performance"]

[[planning.rules]]
category = "feature"
all = ["feature"]
'''
INTERLEAVED = ['03.01', '01.01', '02.01', '02.02', '03.02', '01.02', '02.03', '02.04', '01.03', '02.05', '02.06',
               '01.04', '01.05', '01.06']


def units(result):
    return [row['unit'] for row in result['forecast']]


def window(root):
    state = state_storage.decode_state((root / 'task-state.json').read_bytes(), 'state')
    return state.get('scheduling')


class SchedulingCase(ProductCase):
    def setUp(self):
        super().setUp()
        initialize(self.root)
        for i in range(1, 7):
            add_task(self.root, f'01.{i:02}', title=f'Perf {i}', priority=98, labels=['performance'])
        for i in range(1, 7):
            add_task(self.root, f'02.{i:02}', title=f'Feature {i}', priority=100, labels=['feature'])
        add_task(self.root, '03.01', title='Urgent fix', priority=20, labels=['bug'])
        add_task(self.root, '03.02', title='Docs', priority=100, labels=['docs'])
        self.config = self.root / 'queuetie.toml'
        self.unconfigured = self.config.read_text()

    def configure(self, text=POLICY):
        self.config.write_text(self.unconfigured + text)

    def complete(self, ident):
        done_task(self.root, ident, message=f'Completed {ident}.')


class BalancingTests(SchedulingCase):
    def test_unconfigured_projects_are_unchanged(self):
        result = Tracker(self.root).plan(20)
        self.assertEqual(units(result)[:3], ['03.01', '01.01', '01.02'])  # priority, then catalogue
        self.assertNotIn('scheduling', result)
        self.assertTrue(all(not {'band', 'category', 'rule', 'skipped', 'decided_by'} & set(row)
                            for row in result['forecast']))
        self.complete('03.01')
        self.assertIsNone(window(self.root))

    def test_weights_interleave_categories_across_real_completions(self):
        self.configure()
        forecast = Tracker(self.root).plan(14)
        self.assertEqual(units(forecast), INTERLEAVED)
        rows = {row['unit']: row for row in forecast['forecast']}
        self.assertEqual((rows['03.01']['band'], rows['03.01']['category'], rows['03.01']['rule'],
                          rows['03.01']['decided_by']), ('urgent', 'other', None, 'band'))
        self.assertEqual((rows['01.01']['category'], rows['01.01']['rule'], rows['01.01']['decided_by']),
                         ('performance', 1, 'balance'))
        self.assertEqual(rows['01.01']['skipped'], [{'category': 'feature', 'reason': 'ahead'},
                                                    {'category': 'other', 'reason': 'ahead'}])
        self.assertEqual((rows['01.05']['decided_by'], rows['01.06']['decided_by']), ('catalogue', None))
        seen = []
        for _ in range(8):
            seen.append(Tracker(self.root).plan(1)['forecast'][0]['unit'])
            self.complete(seen[-1])
        self.assertEqual(seen, INTERLEAVED[:8])
        stored = window(self.root)
        self.assertEqual(stored['window'], [[[i], 'other' if i.startswith('03') else
                                             'performance' if i.startswith('01') else 'feature'] for i in seen])
        # The remaining forecast continues the pattern rather than restarting it.
        self.assertEqual(units(Tracker(self.root).plan(6)), INTERLEAVED[8:])

    def test_urgent_band_precedes_without_displacing_active_work(self):
        self.configure()
        change_state(self.root, 'select', ident='02.03', reason='Already started')
        result = Tracker(self.root).plan(3)
        self.assertEqual([(r['unit'], r['decided_by']) for r in result['forecast']],
                         [('02.03', 'continuity'), ('03.01', 'band'), ('01.01', 'balance')])

    def test_hard_constraints_and_deferrals_stay_binding(self):
        self.configure()
        edit_task(self.root, '03.01', changes=dict(requires=['02.06']))
        change_sequence(self.root, 'add', 'perf-order', title='Perf order', items=['01.02', '01.01'],
                        start_requires=['02.04'])
        change_state(self.root, 'defer', ident='03.02', indefinite=True, reason='Waiting on review')
        result = Tracker(self.root).plan(20)
        order = units(result)
        self.assertLess(order.index('02.06'), order.index('03.01'))   # urgent, but required work first
        self.assertLess(order.index('01.02'), order.index('01.01'))   # sequence order
        self.assertLess(order.index('02.04'), order.index('01.02'))   # container start barrier
        self.assertEqual([r['unit'] for r in result['forecast'] if r['fallback']], ['03.02'])
        first = result['forecast'][0]
        self.assertEqual(first['skipped'][-1], {'category': 'other', 'reason': 'deferred'})

    def test_empty_categories_overlaps_fallback_and_joint_units(self):
        self.configure(POLICY + '''
[[planning.categories]]
name = "security"
weight = 5

[[planning.rules]]
category = "security"
any = ["security"]
''')
        add_task(self.root, '04.01', title='Fast feature', priority=100, labels=['performance', 'feature'], unit='pair')
        add_task(self.root, '04.02', title='Secure partner', priority=100, labels=['security'], unit='pair')
        tracker = Tracker(self.root)
        result = tracker.plan(30)
        rows = {row['unit']: row for row in result['forecast']}
        # First match wins for overlapping labels, including the union of a joint unit's members.
        self.assertEqual((rows['unit:pair']['category'], rows['unit:pair']['rule']), ('performance', 1))
        self.assertEqual((rows['03.02']['category'], rows['03.02']['rule']), ('other', None))
        # Security work exists only inside the joint unit, which classifies as performance.
        self.assertEqual({s['reason'] for s in rows['03.01']['skipped'] if s['category'] == 'security'}, {'none'})
        self.assertEqual(classify(tracker.config.planning, {'feature', 'performance'}), ('performance', 1))
        # The heavy empty category never accumulates catch-up debt it could later spend.
        self.assertEqual(result['scheduling']['window']['counts']['security'], 0)
        self.assertEqual(len(units(result)), 15)

    def test_window_tracks_completion_overrides_reopening_labels_and_policy(self):
        self.configure()
        add_task(self.root, '04.01', title='Joint perf', priority=98, labels=['performance'], unit='pair')
        add_task(self.root, '04.02', title='Joint partner', priority=98, unit='pair')
        # A reasoned override counts as what was actually completed.
        change_state(self.root, 'select', ident='02.05', reason='Customer request')
        self.complete('02.05')
        self.complete('04.01')
        self.assertEqual(window(self.root)['window'], [[['02.05'], 'feature']])  # the unit is not finished yet
        self.complete('04.02')
        self.assertEqual(window(self.root)['window'], [[['02.05'], 'feature'], [['04.01', '04.02'], 'performance']])
        # Later label edits do not reclassify completed work.
        edit_task(self.root, '02.05', changes=dict(labels=['performance']))
        self.assertEqual(window(self.root)['window'][0], [['02.05'], 'feature'])
        reopen_task(self.root, '04.02', reason='Regression found')
        self.assertEqual(window(self.root)['window'], [[['02.05'], 'feature']])
        # A renamed category's entries are ignored; a smaller window truncates.
        self.configure(POLICY.replace('"feature"', '"delivery"').replace('window = 12', 'window = 4'))
        report = Tracker(self.root).plan(1)['scheduling']['window']
        self.assertEqual((report['counts'], report['limit'], report['policy_changed']),
                         ({'performance': 0, 'delivery': 0, 'other': 0}, 4, True))
        for ident in ('03.01', '03.02', '01.01', '01.02'):
            self.complete(ident)
        self.assertEqual(window(self.root)['window'], [[['03.01'], 'other'], [['03.02'], 'other'],
                                                       [['01.01'], 'performance'], [['01.02'], 'performance']])

    def test_interrupted_completion_appends_once_on_recovery(self):
        self.configure()
        real = completion.recover_completion
        calls = []

        def interrupt(*args, **kwargs):
            calls.append(1)
            if len(calls) == 2:
                raise KeyboardInterrupt
            return real(*args, **kwargs)
        with mock.patch.object(completion, 'recover_completion', side_effect=interrupt), \
             self.assertRaises(KeyboardInterrupt):
            self.complete('01.01')
        self.assertIsNone(window(self.root))
        change_state(self.root, 'sync')
        self.assertEqual(window(self.root)['window'], [[['01.01'], 'performance']])
        self.complete('01.01')  # an exact retry adds nothing
        self.assertEqual(window(self.root)['window'], [[['01.01'], 'performance']])


class BandAndReleaseTests(ProductCase):
    def test_band_precedes_release(self):
        import test_release_order
        test_release_order.world(self.root)
        config = self.root / 'queuetie.toml'
        config.write_text(config.read_text() + '''
[planning]
order = "release"
fallback = "work"

[[planning.bands]]
name = "urgent"
max_priority = 55

[[planning.bands]]
name = "normal"

[[planning.categories]]
name = "work"
weight = 1
''')
        result = Tracker(self.root).plan(20)
        rows = [(r['unit'], r['band'], r['release'], r['decided_by']) for r in result['forecast']]
        # Urgent 02.01 (priority 50, r2) and 03.01 (priority 10, no release) precede all of r1's
        # normal work; within the urgent band, release still orders them.
        self.assertEqual(rows[:4], [('02.01', 'urgent', 'r2', 'release'), ('03.01', 'urgent', None, 'band'),
                                    ('unit:pair', 'normal', 'r1', 'priority'), ('04.01', 'normal', 'r1', 'priority')])
        self.assertEqual([r[0] for r in rows[4:]], ['01.02', '01.01', 'G41.1', 'G51.1', 'G42.1', 'G52.1'])


class RecoveryAndInspectionTests(SchedulingCase):
    def test_missing_and_invalid_windows_restart_balancing_from_empty(self):
        self.configure()
        self.assertEqual(Tracker(self.root).plan(1)['scheduling']['window']['status'], 'missing')
        self.complete('03.01')
        path = self.root / 'task-state.json'
        state = state_storage.decode_state(path.read_bytes(), 'state')
        state['scheduling']['window'] = [['not a list', 'feature']]
        path.write_text(state_storage.dumps_state(state))
        result = Tracker(self.root).plan(3)
        self.assertEqual(result['scheduling']['window']['status'], 'invalid')
        self.assertIn(INVALID_WINDOW, result['scheduling']['warnings'])
        self.assertEqual(units(result), ['01.01', '02.01', '03.02'])  # every count restarts at 0
        codes = [w['code'] for w in check_project(Tracker(self.root))['warnings']]
        self.assertIn('invalid-scheduling-window', codes)
        self.complete('01.01')
        self.assertEqual(window(self.root)['window'], [[['01.01'], 'performance']])
        self.assertNotIn('invalid-scheduling-window', [w['code'] for w in check_project(Tracker(self.root))['warnings']])

    def test_inspection_previews_and_views_change_nothing(self):
        self.configure()
        self.complete('03.01')
        change_state(self.root, 'sync')
        before = self.files()
        stored = window(self.root)
        Tracker(self.root).plan(20)
        preview = self.root.parent / (self.root.name + '-preview.toml')
        self.addCleanup(preview.unlink, missing_ok=True)
        preview.write_text(POLICY.replace('weight = 2', 'weight = 1'))
        self.cli('plan', '--next', '20', '--policy', str(preview))
        self.cli('--json', 'plan', '--next', '20')
        self.cli('check', '--generated')
        self.assertEqual(self.files(), before)
        change_state(self.root, 'sync')
        self.assertEqual(window(self.root), stored)

    def test_cli_api_preview_and_view_agree(self):
        self.configure()
        change_state(self.root, 'sync')
        native = Tracker(self.root).plan(14)
        data = json.loads(self.cli('--json', 'plan', '--next', '14').stdout)['data']
        self.assertEqual(data['forecast'], json.loads(json.dumps(native['forecast'])))
        self.assertEqual(units(Project(self.root).capture().plan(14).data), INTERLEAVED)
        human = self.cli('plan', '--next', '3').stdout
        self.assertIn('Scheduling policy: bands urgent, normal; categories performance ×1, feature ×2, other ×1; '
                      'fallback other', human)
        self.assertIn('Completion window: missing; 0 of 12 recent units (performance 0, feature 0, other 0)', human)
        self.assertIn('2. 01.01 — Perf 1 [ready now; band normal; performance by rule 1; ranked by balance]', human)
        self.assertIn('   Skipped: feature (ahead), other (ahead)', human)
        todo = (self.root / 'TODO.md').read_text()
        self.assertIn('(ready now; band urgent; other by fallback; ranked by band; skipped performance (outranked), '
                      'feature (outranked)).', todo)
        # Preview a different policy without configuring it.
        preview = self.root.parent / (self.root.name + '-preview.toml')
        self.addCleanup(preview.unlink, missing_ok=True)
        preview.write_text(POLICY.replace('weight = 2', 'weight = 1'))
        shown = json.loads(self.cli('--json', 'plan', '--next', '6', '--policy', str(preview)).stdout)['data']
        self.assertTrue(shown['scheduling']['preview'])
        self.assertEqual(units(shown), ['03.01', '01.01', '02.01', '03.02', '01.02', '02.02'])  # equal weights rotate
        api = Project(self.root).capture().plan(6, policy=validate_settings(json.loads(json.dumps(
            dict(order='priority', bands=[{'name': 'all'}])))))
        self.assertEqual(units(api.data)[:2], ['03.01', '01.01'])
        preview.write_text(POLICY + '\n[defaults]\npriority = 1\n')
        refused = self.cli('plan', '--policy', str(preview), expected=2)
        self.assertIn('contains only a [planning] table', refused.stderr)


class PolicyConfigurationTests(ProductCase):
    def test_validation_round_trip_and_rule_warnings(self):
        initialize(self.root)
        config = self.root / 'queuetie.toml'
        original = config.read_text()
        for table, message in (
                ('[[planning.categories]]\nname = "a"\nweight = 1\n', 'need a fallback category'),
                ('fallback = "x"\n', 'need declared categories'),
                ('[[planning.bands]]\nname = "a"\nmax_priority = 5\n', 'omit max_priority'),
                ('[[planning.bands]]\nname = "a"\nmax_priority = 5\n[[planning.bands]]\nname = "b"\nmax_priority = 5\n'
                 '[[planning.bands]]\nname = "c"\n', 'above the previous band'),
                ('fallback = "a"\n[[planning.categories]]\nname = "a"\nweight = 0\n', 'weight must be an integer'),
                ('fallback = "a"\n[[planning.categories]]\nname = "a"\nweight = 1\n[[planning.rules]]\ncategory = "b"\n'
                 'any = ["x"]\n', 'unknown category'),
                ('fallback = "a"\n[[planning.categories]]\nname = "a"\nweight = 1\n[[planning.rules]]\ncategory = "a"\n',
                 'nonempty all, any or none'),
                ('[[planning.bands]]\nname = "Urgent"\n', 'lowercase kebab-case')):
            config.write_text(original + '\n[planning]\n' + table)
            with self.subTest(table=table), self.assertRaisesRegex(TaskError, message):
                Config.load(self.root)
        config.write_text(original + POLICY)
        loaded = Config.load(self.root)
        config.write_text(original.split('\n[planning]')[0])
        reread = Config.load(self.root)
        self.assertNotIn('[planning]', reread.text())
        self.assertIn('[[planning.rules]]\ncategory = "feature"\nall = ["feature"]\n', loaded.text())
        import tomllib
        self.assertEqual(validate_settings(tomllib.loads(loaded.text())['planning']), loaded.planning)
        settings = validate_settings(dict(fallback='a', categories=[{'name': 'a', 'weight': 1}, {'name': 'b', 'weight': 1}],
                                          rules=[{'category': 'a', 'any': ['perf', 'speed']},
                                                 {'category': 'b', 'all': ['perf', 'ux']},
                                                 {'category': 'b', 'all': ['x'], 'none': ['x']},
                                                 {'category': 'b', 'any': ['speed'], 'none': ['ux']}]))
        self.assertEqual(rule_warnings(settings), [
            'planning rule 2 (b) can never match: rule 1 (a) always matches first',
            'planning rule 3 (b) can never match: its labels contradict',
            'planning rule 4 (b) can never match: rule 1 (a) always matches first'])
        config.write_text(original + '\n[planning]\nfallback = "a"\n[[planning.categories]]\nname = "a"\nweight = 1\n'
                          '[[planning.rules]]\ncategory = "a"\nany = ["x"]\n[[planning.rules]]\ncategory = "a"\nall = ["x"]\n')
        codes = [w['code'] for w in check_project(Tracker(self.root))['warnings']]
        self.assertEqual(codes, ['unreachable-planning-rule'])


class BalanceRegressionTests(ProductCase):
    """44.05: the Plymux architect's reports against 44.02."""
    def setUp(self):
        super().setUp()
        initialize(self.root)
        self.config = self.root / 'queuetie.toml'
        self.original = self.config.read_text()

    def policy(self, categories, *, window=None, rules=()):
        text = '\n[planning]\nfallback = "' + categories[-1][0] + '"\n'
        if window is not None:
            text += f'window = {window}\n'
        for name, weight in categories:
            text += f'\n[[planning.categories]]\nname = "{name}"\nweight = {weight}\n'
        for category, labels in rules:
            text += f'\n[[planning.rules]]\ncategory = "{category}"\nany = {json.dumps(labels)}\n'
        self.config.write_text(self.original + text)

    def test_the_smallest_window_rotates_through_every_category(self):
        for group, label in (('01', 'a'), ('02', 'b'), ('03', 'c')):
            for i in range(1, 4):
                add_task(self.root, f'{group}.{i:02}', title=f'{label} {i}', labels=[label])
        self.policy([('a', 1), ('b', 1), ('c', 1)], window=3, rules=[('a', ['a']), ('b', ['b'])])
        forecast = units(Tracker(self.root).plan(9))
        seen = []
        for _ in range(9):
            seen.append(Tracker(self.root).plan(1)['forecast'][0]['unit'])
            done_task(self.root, seen[-1], message=f'Completed {seen[-1]}.')
        self.assertEqual(seen, forecast)
        # Every run of three consecutive recommendations covers all three categories.
        for start in range(0, 9, 3):
            self.assertEqual({ident[:2] for ident in seen[start:start + 3]}, {'01', '02', '03'}, seen)

    def test_short_windows_and_oversized_weights_are_refused(self):
        add_task(self.root, '01.01', title='Work')
        self.policy([('a', 1), ('b', 1), ('c', 1)], window=2)
        with self.assertRaisesRegex(TaskError, r'window must be at least the total category weight \(3\)'):
            Config.load(self.root)
        self.policy([('a', 600), ('b', 401)])
        with self.assertRaisesRegex(TaskError, 'weights total 1001; at most 1000'):
            Config.load(self.root)

    def test_a_joint_unit_keeps_one_category_through_partial_completion(self):
        add_task(self.root, '01.01', title='Fast part', labels=['performance'], unit='pair')
        add_task(self.root, '01.02', title='Feature part', labels=['feature'], unit='pair')
        add_task(self.root, '02.01', title='Other work')
        self.policy([('performance', 1), ('feature', 1), ('other', 1)],
                    rules=[('performance', ['performance']), ('feature', ['feature'])])

        def category():
            rows = {r['unit']: r for r in Tracker(self.root).plan(5)['forecast']}
            return rows['unit:pair']['category'], rows['unit:pair']['rule']
        self.assertEqual(category(), ('performance', 1))
        done_task(self.root, '01.01', message='Fast part done.')
        self.assertEqual(category(), ('performance', 1))  # not reclassified by its remaining member
        done_task(self.root, '01.02', message='Feature part done.')
        self.assertEqual(window(self.root)['window'], [[['01.01', '01.02'], 'performance']])

    def test_the_default_window_never_outgrows_what_reads_accept(self):
        add_task(self.root, '01.01', title='Work', labels=['a'])
        self.policy([('a', 600), ('b', 400)], rules=[('a', ['a'])])
        settings = Config.load(self.root).planning
        from queuetie.scheduling import WINDOW_LIMIT, digest, window_limit
        self.assertEqual(window_limit(settings), WINDOW_LIMIT)
        path = self.root / 'task-state.json'
        state = state_storage.decode_state(path.read_bytes(), 'state')
        state['scheduling'] = {'policy': digest(settings), 'window': [[['09.99'], 'b']] * WINDOW_LIMIT}
        path.write_text(state_storage.dumps_state(state))
        done_task(self.root, '01.01', message='Completed.')
        stored = window(self.root)['window']
        self.assertEqual((len(stored), stored[-1]), (WINDOW_LIMIT, [['01.01'], 'a']))
        report = Tracker(self.root).plan(1)['scheduling']['window']
        self.assertEqual((report['status'], report['retained']), ('retained', WINDOW_LIMIT))


class ExpiredDeferralRankTests(SchedulingCase):
    """44.06: expiry restores consideration within a band; it does not confer urgency."""
    def expire(self, ident):
        change_state(self.root, 'defer', ident=ident, until='2000-01-01', reason='Revisit after review')
        self.assertEqual(Tracker(self.root).deferral(ident)['state'], 'reconsider now')

    def test_unconfigured_projects_still_reconsider_first(self):
        self.expire('02.06')
        self.assertEqual(units(Tracker(self.root).plan(2)), ['02.06', '03.01'])

    def test_an_expired_deferral_follows_urgent_work_and_leads_its_own_band(self):
        self.configure()
        self.expire('02.06')
        rows = Tracker(self.root).plan(3)['forecast']
        self.assertEqual([(r['unit'], r['band'], r['decided_by']) for r in rows],
                         [('03.01', 'urgent', 'band'), ('02.06', 'normal', 'reconsider'),
                          ('01.01', 'normal', 'balance')])
        change_state(self.root, 'select', ident='01.03', reason='Already started')
        self.assertEqual([(r['unit'], r['decided_by']) for r in Tracker(self.root).plan(3)['forecast']],
                         [('01.03', 'continuity'), ('03.01', 'band'), ('02.06', 'reconsider')])
