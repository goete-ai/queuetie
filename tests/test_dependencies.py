"""Dependency explanations agree with actual planner readiness without writing."""
from copy import deepcopy
import json
from queuetie.errors import TaskError
from queuetie.lifecycle import restore_task
from queuetie.operations import change_state
from queuetie.removal import remove_tasks
from queuetie.sequence_ops import change_sequence
from queuetie.tracker import Tracker
from test_workflow import CatalogueCase, task


class DependencyInspectionTests(CatalogueCase):
    def inspect(self, ident, **kwargs):
        return self.tracker(**kwargs).status(ident, dependencies=True)

    def test_diamond_paths_distinguish_immediate_readiness_from_transitive_reach(self):
        self.catalogue(task('01.01'), task('01.02', requires=['01.01']),
                       task('01.03', after=['01.01']), task('01.04', requires=['01.02', '01.03']))
        report = self.inspect('01.01')
        rows = report['dependants']
        self.assertEqual([r['task'] for r in rows], ['01.02', '01.03', '01.04'])
        self.assertEqual([r['direct'] for r in rows], [True, True, False])
        self.assertEqual([r['newly_selectable'] for r in rows], [True, True, False])
        self.assertEqual([e['task'] for e in rows[2]['path']], ['01.02', '01.04'])
        self.assertEqual([b['task'] for b in rows[2]['blockers_after']], ['01.02', '01.03'])
        self.assertTrue(report['hypothetical_completion']['allowed_now'])

    def test_two_unfinished_prerequisites_do_not_falsely_unlock_direct_dependant(self):
        self.catalogue(task('01.01'), task('01.02'), task('01.03', requires=['01.01', '01.02']))
        row = self.inspect('01.01')['dependants'][0]
        self.assertTrue(row['direct'])
        self.assertFalse(row['newly_selectable'])
        self.assertFalse(row['prerequisite_ready_after'])
        self.assertEqual(row['blockers_after'], [{'task': '01.02', 'kinds': ['requires']}])

    def test_final_gate_waits_for_earlier_gate_and_gate_group_edges_keep_kinds(self):
        self.catalogue(task('01.01'), task('G01.1'), task('G01.2'), task('02.01', requires=['G01']))
        report = self.inspect('01.01')
        rows = {r['task']: r for r in report['dependants']}
        self.assertTrue(rows['G01.1']['newly_selectable'])
        self.assertFalse(rows['G01.2']['newly_selectable'])
        self.assertIn({'task': 'G01.1', 'kinds': ['final group gate']}, rows['G01.2']['blockers_after'])
        self.assertEqual(rows['G01.1']['path'][0]['kinds'], ['group implementation'])
        self.assertFalse(rows['02.01']['direct'])
        self.complete('01.01')
        self.assertIn('final group gate', self.inspect('G01.1')['dependants'][0]['path'][0]['kinds'])

    def test_named_sequence_order_is_not_numeric_order_and_other_sequence_stays_independent(self):
        self.catalogue(task('01.01'), task('01.02'), task('01.03'), task('02.01'), task('02.02'))
        change_sequence(self.root, 'add', 'ordered', title='Delivery', items=['01.03', '01.01', '01.02'])
        change_sequence(self.root, 'add', 'independent', title='Other', items=['02.01', '02.02'])
        report = self.inspect('01.03')
        seq = report['sequence_detail']
        self.assertEqual((seq['position'], seq['next'], seq['next_pending'], seq['next_pending_after']), (1, '01.01', '01.03', '01.01'))
        self.assertEqual([r['task'] for r in report['dependants']], ['01.01', '01.02'])
        self.assertEqual(report['dependants'][0]['path'][0]['kinds'], ['sequence ordered'])
        self.assertEqual(self.inspect('01.02')['sequence_detail']['position'], 3)
        self.assertIsNone(self.inspect('01.02')['sequence_detail']['next'])

    def test_completed_sequence_prefix_shows_next_pending_and_cannot_unlock_twice(self):
        self.catalogue(task('01.01', done=True), task('01.02'))
        change_sequence(self.root, 'add', 'ordered', title='Delivery', items=['01.01', '01.02'])
        report = self.inspect('01.01')
        self.assertEqual(report['sequence_detail']['next_pending'], '01.02')
        self.assertEqual(report['hypothetical_completion']['tasks'], [])
        self.assertFalse(report['hypothetical_completion']['allowed_now'])
        self.assertEqual(report['hypothetical_completion']['newly_selectable_units'], [])
        self.assertFalse(report['dependants'][0]['newly_selectable'])

    def test_all_completed_sequence_has_no_next_outstanding_member(self):
        self.catalogue(task('01.01', done=True), task('01.02', done=True))
        change_sequence(self.root, 'add', 'ordered', title='Delivery', items=['01.01', '01.02'])
        report = self.inspect('01.01')
        self.assertIsNone(report['sequence_detail']['next_pending'])
        self.assertIsNone(report['sequence_detail']['next_pending_after'])
        self.assertFalse(report['dependants'][0]['selectable_after'])

    def test_optional_and_deferred_units_are_not_implicitly_enabled_or_aged(self):
        self.optional_policy('90')
        self.catalogue(task('01.01'), task('02.01', requires=['01.01']), task('90.01', requires=['01.01']))
        change_state(self.root, 'defer', ident='02.01', reason='Wait for external review', interval=5)
        report = self.inspect('01.01')
        effect = report['hypothetical_completion']
        self.assertEqual([r['unit'] for r in effect['newly_prerequisite_ready_units']], ['02.01', '90.01'])
        self.assertEqual(effect['newly_selectable_units'], [])
        self.assertTrue(all(r['prerequisite_ready_after'] for r in report['dependants']))
        enabled = self.inspect('01.01', include_optional=True)
        self.assertEqual([r['unit'] for r in enabled['hypothetical_completion']['newly_selectable_units']], ['90.01'])
        self.assertEqual(report['dependants'][0]['deferrals'][0]['remaining_commits'], 5)

    def test_joint_partners_inherit_external_paths_and_readiness_counts_once_per_unit(self):
        self.catalogue(task('01.01'), task('02.01', unit='pair', requires=['01.01', '02.02']),
                       task('02.02', unit='pair', requires=['02.01']))
        report = self.inspect('01.01')
        self.assertEqual([r['task'] for r in report['dependants']], ['02.01', '02.02'])
        self.assertEqual([r['path'][0]['member'] for r in report['dependants']], ['02.01', '02.01'])
        self.assertTrue(all(r['direct'] and r['newly_selectable'] for r in report['dependants']))
        units = report['hypothetical_completion']['newly_selectable_units']
        self.assertEqual(len(units), 1)
        self.assertEqual(units[0]['tasks'], ['02.01', '02.02'])
        internal = self.inspect('02.01')
        self.assertEqual(internal['dependants'], [])
        self.assertEqual(len(internal['internal_references']), 2)
        self.assertTrue(all(not r['blocking'] for r in internal['internal_references']))

    def test_completing_one_partner_never_finishes_the_other_or_the_group_gate(self):
        self.catalogue(task('01.01', unit='pair'), task('01.02', unit='pair'), task('G01.1'))
        report = self.inspect('01.01')
        self.assertEqual(report['hypothetical_completion']['tasks'], ['01.01'])
        self.assertEqual(report['hypothetical_completion']['newly_selectable_units'], [])
        self.assertEqual(report['dependants'][0]['blockers_after'], [{'task': '01.02', 'kinds': ['group implementation']}])

    def test_archived_dependencies_are_historical_not_live_edges(self):
        self.catalogue(task('01.01'), task('02.01', requires=['01.01']))
        remove_tasks(self.root, ['02.01'])
        report = self.inspect('02.01')
        self.assertFalse(report['live'])
        self.assertEqual(report['metadata']['requires'], ['01.01'])
        self.assertEqual(report['prerequisites'], [])
        self.assertEqual(report['dependants'], [])
        self.assertFalse(report['hypothetical_completion']['allowed_now'])
        self.assertEqual(self.inspect('01.01')['dependants'], [])
        restore_task(self.root, '02.01')
        self.assertEqual(self.inspect('01.01')['dependants'][0]['task'], '02.01')

    def test_completed_dependants_are_visible_but_never_newly_selectable(self):
        self.catalogue(task('01.01'), task('01.02', requires=['01.01'], done=True))
        row = self.inspect('01.01')['dependants'][0]
        self.assertEqual(row['state'], 'done')
        self.assertFalse(row['selectable_after'])
        self.assertFalse(row['newly_selectable'])

    def test_source_completion_barriers_are_separate_from_conditional_after_values(self):
        self.optional_policy('90')
        self.catalogue(task('01.01'), task('01.02', requires=['01.01']), task('01.03', requires=['01.02']), task('90.01'))
        report = self.inspect('01.02')
        self.assertFalse(report['hypothetical_completion']['allowed_now'])
        self.assertEqual(report['hypothetical_completion']['blockers'], ['01.01'])
        self.assertTrue(report['dependants'][0]['selectable_after'])
        optional = self.inspect('90.01')['hypothetical_completion']
        self.assertFalse(optional['allowed_now']); self.assertTrue(optional['policy_excluded'])
        self.assertTrue(self.inspect('90.01', include_optional=True)['hypothetical_completion']['allowed_now'])

    def test_partial_joint_claim_keeps_completion_barrier_without_changing_planning(self):
        self.catalogue(task('01.01'), task('02.01', requires=['01.01'], unit='pair', done=True), task('02.02', unit='pair'))
        report = self.inspect('02.02')
        self.assertEqual(report['blockers'], [])
        self.assertFalse(report['hypothetical_completion']['allowed_now'])
        self.assertEqual(report['hypothetical_completion']['blockers'], ['01.01'])
        self.assertFalse(report['prerequisites'][0]['currently_blocking'])

    def test_hypothesis_matches_a_staged_completion_ready_set_without_publication(self):
        self.catalogue(task('01.01'), task('01.02', requires=['01.01']), task('01.03'),
                       task('01.04', requires=['01.01', '01.03']), task('02.01'))
        tracker = self.tracker(); before = self.snapshot()
        report = tracker.status('01.01', dependencies=True)
        offset = tracker.tasks['01.01'].checkbox_offset
        text = tracker.catalogue_text[:offset] + 'x' + tracker.catalogue_text[offset + 1:]
        staged = Tracker(self.root, state=deepcopy(tracker.state), catalogue_text=text, config=tracker.config,
                         policy=(tracker.optional_policy, tracker.policy_bytes), _head=tracker.head)
        before_units = {r['unit'] for r in tracker.plan()['ready']}
        after_units = {r['unit'] for r in staged.plan()['ready']}
        self.assertEqual(after_units - before_units, {r['unit'] for r in report['hypothetical_completion']['newly_selectable_units']})
        self.assertEqual(self.snapshot(), before)

    def test_paths_and_ready_reports_are_detached_and_consistent_with_reopening_impact(self):
        self.catalogue(task('01.01', done=True), task('01.02', after=['01.01'], done=True), task('01.03', requires=['01.02'], done=True))
        tracker = self.tracker()
        report = tracker.status('01.01', dependencies=True)
        self.assertEqual([r['path'] for r in report['dependants']], [r['path'] for r in tracker.reopen_impact('01.01')['affected']])
        saved = deepcopy(report)
        report['dependants'][0]['path'][0]['kinds'].append('fake')
        report['members'].append('99.99')
        self.assertEqual(tracker.status('01.01', dependencies=True), saved)

    def test_cli_human_and_json_views_are_side_effect_free_and_match_snapshot(self):
        self.catalogue(task('01.01'), task('01.02', requires=['01.01']), task('01.03', requires=['01.02']))
        before = self.snapshot(); report = self.inspect('01.01')
        self.assertEqual(json.loads(self.assert_cli_ok('status', '01.01', '--dependencies', '--json').stdout)['data'], report)
        human = self.assert_cli_ok('status', '01.01', '--dependencies').stdout
        for text in ('direct', 'transitive', 'requires', 'newly selectable', 'Still waiting for: 01.02', 'Conditional newly selectable units: 01.02'):
            self.assertIn(text, human)
        self.assertEqual(self.snapshot(), before)

    def test_no_dependants_and_unknown_or_conflicting_views_have_defined_outcomes(self):
        self.catalogue(task('01.01'))
        self.assertEqual(self.inspect('01.01')['dependants'], [])
        before = self.snapshot()
        for args in [('status', '--dependencies'), ('status', '99.99', '--dependencies'),
                     ('status', '--sequence', 'a', '--dependencies'), ('status', '01.01', '--dependencies', '--history'),
                     ('status', '01.01', '--dependencies', '--impact'), ('status', '01.01', '--dependencies', '--context'),
                     ('status', '--all', '--dependencies'), ('status', '01.01', '--dependencies', '--search', 'text')]:
            self.assertEqual(self.cli(*args).returncode, 2)
        with self.assertRaises(TaskError):
            self.tracker().status('01.01', dependencies=True, context=True)
        self.assertEqual(self.snapshot(), before)
