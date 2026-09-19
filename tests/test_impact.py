"""Impact reports reuse scheduling edges and require explicit completed sets."""
import json
from queuetie.errors import TaskError
from queuetie.impact import decisions, require_decisions
from queuetie.sequence_ops import change_sequence
from test_workflow import CatalogueCase, task


class ImpactTests(CatalogueCase):
    def test_diamond_has_deterministic_shortest_paths_without_duplicate_claims(self):
        self.catalogue(task('01.01', done=True), task('01.02', requires=['01.01'], done=True),
                       task('01.03', after=['01.01'], done=True),
                       task('01.04', requires=['01.02', '01.03'], done=True),
                       task('01.05', requires=['01.04']))
        before = self.snapshot()
        report = self.tracker().reopen_impact('01.01')
        self.assertEqual(report['required_also'], ['01.02', '01.03', '01.04'])
        self.assertEqual(report['pending_dependants'], ['01.05'])
        self.assertEqual([r['direct'] for r in report['affected']], [True, True, False])
        self.assertEqual([e['task'] for e in report['affected'][-1]['path']], ['01.02', '01.04'])
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(report, json.loads(self.assert_cli_ok('status', '01.01', '--impact', '--json').stdout)['data'])
        self.assertIn('transitive', self.assert_cli_ok('status', '01.01', '--impact').stdout)

    def test_automatic_gates_and_final_gate_group_references_are_included(self):
        self.catalogue(task('01.01', done=True), task('G01.1', done=True), task('G01.2', done=True),
                       task('02.01', requires=['G01'], done=True))
        report = self.tracker().reopen_impact('01.01')
        self.assertEqual(report['required_also'], ['G01.1', 'G01.2', '02.01'])
        self.assertIn('group implementation', report['affected'][0]['path'][0]['kinds'])
        report = self.tracker().reopen_impact('G01.1')
        self.assertIn('final group gate', report['affected'][0]['path'][0]['kinds'])

    def test_completed_sequence_suffix_only_and_pending_suffix_unchanged(self):
        self.catalogue(task('01.01', done=True), task('01.02', done=True), task('01.03'))
        change_sequence(self.root, 'add', 'chain', title='Ordered', items=['01.01', '01.02', '01.03'])
        report = self.tracker().reopen_impact('01.01')
        self.assertEqual(report['required_also'], ['01.02'])
        self.assertEqual(report['affected'][0]['path'][0]['kinds'], ['sequence chain'])

    def test_joint_unit_inherits_external_requirements_but_not_internal_completion(self):
        self.catalogue(task('01.01', done=True),
                       task('02.01', requires=['02.02', '01.01'], unit='pair', done=True),
                       task('02.02', requires=['02.01'], unit='pair', done=True))
        self.assertEqual(self.tracker().reopen_impact('01.01')['required_also'], ['02.01', '02.02'])
        self.assertEqual(self.tracker().reopen_impact('02.01')['required_also'], [])
        path = self.tracker().reopen_impact('01.01')['affected'][1]['path'][0]
        self.assertEqual(path['member'], '02.01')

    def test_optional_completed_claims_are_not_hidden_by_planning_policy(self):
        self.optional_policy('90')
        self.catalogue(task('01.01', done=True), task('90.01', requires=['01.01'], done=True))
        report = self.tracker().reopen_impact('01.01')
        self.assertEqual(report['required_also'], ['90.01'])
        self.assertTrue(report['affected'][0]['optional'])

    def test_paths_traverse_pending_nodes_without_reopening_them(self):
        self.catalogue(task('01.01', done=True), task('01.02', requires=['01.01']),
                       task('01.03', requires=['01.02'], done=True))
        report = self.tracker().reopen_impact('01.01')
        self.assertEqual(report['required_also'], ['01.03'])
        self.assertFalse(report['affected'][0]['direct'])

    def test_no_impact_and_prose_links_never_create_edges(self):
        self.catalogue(task('01.01', done=True), task('01.02', done=True))
        report = self.tracker().reopen_impact('01.01')
        self.assertEqual(report['required_also'], [])
        self.assertTrue(decisions(report, [])['can_apply'])
        require_decisions(report, [])
        for invalid in (['01.02'], ['01.01']):
            with self.assertRaisesRegex(TaskError, 'unexpected'):
                require_decisions(report, invalid)

    def test_missing_conflicting_duplicate_and_invalid_decisions_are_rejected(self):
        self.catalogue(task('01.01', done=True), task('01.02', after=['01.01'], done=True))
        report = self.tracker().reopen_impact('01.01')
        with self.assertRaisesRegex(TaskError, 'missing --also: 01.02.*after'):
            require_decisions(report, [])
        for invalid in (['01.02', '01.02'], '01.02', [None], None):
            with self.assertRaises(TaskError):
                require_decisions(report, invalid)
        require_decisions(report, ['01.02'])

    def test_unknown_pending_and_invalid_cli_modes_fail_without_writes(self):
        self.catalogue(task('01.01'))
        before = self.snapshot()
        for args in [('status', '01.01', '--impact'), ('status', '99.99', '--impact'),
                     ('status', '--impact'), ('status', '--sequence', 'a', '--impact'),
                     ('status', '01.01', '--impact', '--context')]:
            self.assertEqual(self.cli(*args).returncode, 2)
        self.assertEqual(self.snapshot(), before)
