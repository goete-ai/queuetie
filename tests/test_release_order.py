"""44.01: opt-in release order ranks eligible work by release before priority.

Release r1 is declared first and commits milestone `first`; r2 commits `second`.
01.02 needs unowned 04.01 and joint-unit member 02.03, so both rank with r1 even
though `second` owns the joint unit. 03.01 is in no release. Priorities say the
opposite of release order, so every case shows which one decided.
"""
import json

from queuetie.config import Config
from queuetie.errors import TaskError
from queuetie.milestone_ops import change_milestone
from queuetie.operations import add_task, change_state, done_task, initialize
from queuetie.release_ops import change_release
from queuetie.tracker import Tracker
from test_product import ProductCase

TASKS = (('01.01', 150, {}), ('04.01', 120, {}), ('02.03', 130, dict(unit='pair')),
         ('01.02', 100, dict(requires=['04.01', '02.03'])), ('02.01', 50, {}), ('02.02', 60, dict(unit='pair')),
         ('03.01', 10, {}), ('G41.1', 100, {}), ('G42.1', 100, {}), ('G51.1', 100, {}), ('G52.1', 100, {}))
RELEASE_ORDER = ['unit:pair', '04.01', '01.02', '01.01', 'G41.1', 'G51.1', '02.01', 'G42.1', 'G52.1', '03.01']
PRIORITY_ORDER = ['03.01', '02.01', 'unit:pair', 'G42.1', 'G52.1', '04.01', '01.02', '01.01', 'G41.1', 'G51.1']


def world(root):
    initialize(root)
    for ident, priority, extra in TASKS:
        add_task(root, ident, title='Work ' + ident, priority=priority, **extra)
    change_milestone(root, 'add', 'first', title='First', items=['01.01', '01.02'], gate='G41.1', convert_gate=True)
    change_milestone(root, 'add', 'second', title='Second', items=['02.01', '02.02', '02.03'], gate='G42.1',
                     convert_gate=True)
    change_release(root, 'add', 'r1', title='R1', gate='G51.1', convert_gate=True,
                   commitments=[{'milestone': 'first'}], requires=['G41.1'])
    change_release(root, 'add', 'r2', title='R2', gate='G52.1', convert_gate=True,
                   commitments=[{'milestone': 'second'}], requires=['G42.1'])


def units(result):
    return [row['unit'] for row in result['forecast']]


class ReleaseOrderTests(ProductCase):
    def setUp(self):
        super().setUp()
        world(self.root)
        self.config = self.root / 'queuetie.toml'
        self.unconfigured = self.config.read_bytes()

    def configure(self, order):
        self.config.write_bytes(self.unconfigured + f'\n[planning]\norder = "{order}"\n'.encode())

    def test_unconfigured_and_priority_order_are_unchanged(self):
        reports = []
        for order in (None, 'priority'):
            if order:
                self.configure(order)
            result = Tracker(self.root).plan(20)
            self.assertEqual(units(result), PRIORITY_ORDER)
            self.assertNotIn('order', result)
            self.assertTrue(all('release' not in row and 'decided_by' not in row for row in result['forecast']))
            change_state(self.root, 'sync')
            reports.append((json.dumps(result, sort_keys=True), self.cli('plan', '--next', '20').stdout,
                            (self.root / 'TODO.md').read_text()))
        self.assertEqual(reports[0], reports[1])

    def test_release_order_precedes_priority(self):
        self.configure('release')
        result = Tracker(self.root).plan(20)
        self.assertEqual(result['order'], 'release')
        self.assertEqual(units(result), RELEASE_ORDER)
        rows = {row['unit']: row for row in result['forecast']}
        # Prerequisites of r1's work rank with r1: unowned 04.01, and the joint
        # unit `second` owns, whose member 02.03 01.02 requires.
        self.assertEqual({key: rows[key]['release'] for key in ('04.01', 'unit:pair', '02.01', '03.01')},
                         {'04.01': 'r1', 'unit:pair': 'r1', '02.01': 'r2', '03.01': None})
        self.assertEqual([rows[k]['decided_by'] for k in RELEASE_ORDER],
                         ['priority', 'priority', 'priority', 'release', 'release', 'release',
                          'release', 'release', 'release', None])

    def test_an_expired_deferral_keeps_its_release(self):
        change_state(self.root, 'defer', ident='02.01', until='2000-01-01', reason='Revisit after review')
        self.assertEqual(units(Tracker(self.root).plan(1)), ['02.01'])  # unconfigured: reconsider first
        self.configure('release')
        rows = Tracker(self.root).plan(20)['forecast']
        order = [r['unit'] for r in rows]
        # 44.06: it waits for r1, then leads r2.
        self.assertEqual(order[:7], RELEASE_ORDER[:6] + ['02.01'])
        self.assertEqual(rows[6]['decided_by'], 'release')

    def test_constraints_stay_binding_and_active_work_continues(self):
        self.configure('release')
        result = Tracker(self.root).plan(20)
        rows = {row['unit']: row for row in result['forecast']}
        # 01.02 outranks 04.01 by priority but still waits for it.
        self.assertEqual([b['task'] for b in rows['01.02']['blockers']], ['04.01', '02.03'])
        self.assertFalse(rows['01.02']['ready_now'])
        change_state(self.root, 'select', ident='02.01', reason='Release r2 demo first')
        result = Tracker(self.root).plan(3)
        self.assertEqual([(r['unit'], r['decided_by']) for r in result['forecast']],
                         [('02.01', 'continuity'), ('unit:pair', 'priority'), ('04.01', 'priority')])
        change_state(self.root, 'select', clear=True)
        change_state(self.root, 'defer', ident='04.01', indefinite=True, reason='Waiting on a vendor')
        result = Tracker(self.root).plan(20)
        self.assertNotIn('04.01', [r['unit'] for r in result['forecast'] if not r['fallback']])
        self.assertNotIn('01.02', units(result))
        fallback = [r for r in result['forecast'] if r['fallback']]
        self.assertEqual([(r['unit'], r['release'], r['decided_by']) for r in fallback], [('04.01', 'r1', None)])

    def test_forecasts_agree_with_completing_one_unit_at_a_time(self):
        self.configure('release')
        expected = units(Tracker(self.root).plan(4))
        seen = []
        for _ in expected:
            row = Tracker(self.root).plan(1)['forecast'][0]
            seen.append(row['unit'])
            for ident in row['tasks']:
                done_task(self.root, ident, message=f'Completed {ident}.')
        self.assertEqual(seen, expected)
        self.assertEqual(units(Tracker(self.root).plan(2)), ['G41.1', 'G51.1'])

    def test_plan_reads_without_writing(self):
        self.configure('release')
        change_state(self.root, 'sync')
        before = self.files()
        Tracker(self.root).plan(20)
        self.cli('plan', '--next', '20')
        self.cli('--json', 'plan')
        self.assertEqual(self.files(), before)

    def test_cli_api_and_view_report_the_same_order(self):
        from queuetie.api import Project
        self.configure('release')
        change_state(self.root, 'sync')
        native = Tracker(self.root).plan(20)
        data = json.loads(self.cli('--json', 'plan', '--next', '20').stdout)['data']
        self.assertEqual(units(data), RELEASE_ORDER)
        self.assertEqual([(r['release'], r['decided_by']) for r in data['forecast']],
                         [(r['release'], r['decided_by']) for r in native['forecast']])
        self.assertEqual(units(Project(self.root).capture().plan(20).data), RELEASE_ORDER)
        human = self.cli('plan', '--next', '20').stdout
        self.assertIn('1. 02.03 — Work 02.03 + 02.02 — Work 02.02 [ready now; release r1; ranked by priority]', human)
        self.assertIn('[ready now; no release]', human)
        todo = (self.root / 'TODO.md').read_text()
        self.assertIn('(ready now; joint implementation unit; release r1; ranked by priority).', todo)
        self.assertIn('release r2; ranked by release', todo)


class PlanningConfigurationTests(ProductCase):
    def test_values_fields_and_round_trip(self):
        initialize(self.root)
        config = self.root / 'queuetie.toml'
        original = config.read_text()
        self.assertEqual(Config.load(self.root).planning, {'order': 'priority'})
        self.assertNotIn('[planning]', Config.load(self.root).text())
        for table, message in (('order = "deadline"', 'planning order must be priority or release'),
                               ('order = 1', 'planning order must be priority or release'),
                               ('weights = {}', 'unknown planning policy fields')):
            config.write_text(original + '\n[planning]\n' + table + '\n')
            with self.subTest(table=table), self.assertRaisesRegex(TaskError, message):
                Config.load(self.root)
        config.write_text(original + '\n[planning]\norder = "release"\n')
        loaded = Config.load(self.root)
        self.assertEqual(loaded.planning, {'order': 'release'})
        self.assertIn('\n[planning]\norder = "release"\n', loaded.text())
        initialize(self.root)  # re-initialization keeps the policy
        self.assertEqual(Config.load(self.root).planning, {'order': 'release'})
