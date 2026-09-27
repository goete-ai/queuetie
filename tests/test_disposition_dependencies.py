"""24.04 dependency inspection cannot propose execution of retained off-plan work."""
from __future__ import annotations

from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
import io
import json

from queuetie.cli import main
from queuetie.disposition_operations import transition_tasks
from queuetie.operations import add_task, change_state, done_task, initialize
from queuetie.tracker import Tracker
from disposition_storage_support import PAIR, forbid_providers, managed, store
from test_product import ProductCase


class DispositionDependencyTests(ProductCase):
    def inspect(self, ident, *, include_optional=False):
        before = managed(self.root)
        with forbid_providers():
            row = Tracker(self.root, include_optional=include_optional).status(ident, dependencies=True)
        self.assertEqual(managed(self.root), before)
        return row

    def assert_no_execution(self, row):
        self.assertFalse(row['selectable'])
        self.assertFalse(row['prerequisite_ready'])
        effect = row['hypothetical_completion']
        self.assertEqual(effect['tasks'], [])
        self.assertFalse(effect['allowed_now'])
        self.assertEqual(effect['newly_prerequisite_ready_units'], [])
        self.assertEqual(effect['newly_selectable_units'], [])
        self.assertIn('explicit planning commitment', effect['reason'])

    def test_real_transitions_retain_raw_relationships_without_a_completion_proposal(self):
        initialize(self.root)
        add_task(self.root, '01.01', title='Required implementation')
        add_task(self.root, '02.01', title='Review candidate', aliases=['idea'],
                 requires=['01.01'], after=['01.01'], model_override=deepcopy(PAIR))
        transition_tasks(self.root, ['idea'], 'unplanned', reason='Review before committing')
        for value in ('unplanned', 'rejected'):
            if value == 'rejected':
                transition_tasks(self.root, ['idea'], value, reason='Retain the decision against implementation')
            row = self.inspect('idea')
            self.assertEqual(row['disposition'], value)
            self.assertEqual(row['status'], value)
            self.assertEqual(row['metadata']['requires'], ['01.01'])
            self.assertEqual(row['metadata']['after'], ['01.01'])
            self.assertEqual(row['model_override'], PAIR)
            self.assertEqual(row['prerequisites'], [])
            self.assertEqual(row['dependants'], [])
            self.assertIsNone(row['sequence_detail'])
            self.assert_no_execution(row)

    def test_optional_inclusion_does_not_authorize_offplan_hypothetical_completion(self):
        initialize(self.root, optional_groups=['90'])
        add_task(self.root, '90.01', title='Optional proposal')
        transition_tasks(self.root, ['90.01'], 'unplanned', reason='Optional proposal remains under review')
        for include in (False, True):
            row = self.inspect('90.01', include_optional=include)
            self.assertEqual(row['enabled'], include)
            self.assertEqual(row['hypothetical_completion']['policy_excluded'], not include)
            self.assert_no_execution(row)

    def test_dormant_dependents_are_absent_from_newly_ready_and_selectable_units(self):
        initialize(self.root)
        add_task(self.root, '01.01', title='Prerequisite')
        add_task(self.root, '01.02', title='Committed dependent', requires=['01.01'])
        add_task(self.root, '02.01', title='Review partner one', unit='review-pair', requires=['01.01'])
        add_task(self.root, '02.02', title='Review partner two', unit='review-pair')
        transition_tasks(self.root, ['02.01', '02.02'], 'unplanned', reason='Withdraw complete joint commitment')
        report = self.inspect('01.01')
        self.assertEqual([row['task'] for row in report['dependants']], ['01.02'])
        effect = report['hypothetical_completion']
        self.assertTrue(effect['allowed_now'])
        self.assertEqual([row['tasks'] for row in effect['newly_prerequisite_ready_units']], [['01.02']])
        self.assertEqual([row['tasks'] for row in effect['newly_selectable_units']], [['01.02']])
        self.assertEqual(Tracker(self.root).tasks['02.01'].metadata['requires'], ['01.01'])

    def test_completed_legacy_capture_stays_inspectable_without_new_execution_or_history(self):
        initialize(self.root)
        add_task(self.root, '01.01', title='Captured historical work')
        done_task(self.root, '01.01', message='Retained successful cycle before legacy storage capture')
        store(self.root, 'rejected')
        before = Tracker(self.root)
        state = deepcopy(before.state)
        journal = before.file_bytes('done')
        row = self.inspect('01.01')
        self.assertTrue(row['complete'])
        self.assertEqual(row['disposition'], 'rejected')
        self.assert_no_execution(row)
        after = Tracker(self.root)
        self.assertEqual(after.state, state)
        self.assertLess(after.state['schema'], 8)
        self.assertNotIn('planning_events', after.state)
        self.assertEqual(after.file_bytes('done'), journal)

    def test_human_and_json_cli_are_readonly_provider_free_and_keep_commitment_reason(self):
        initialize(self.root)
        add_task(self.root, '01.01', title='Review café', aliases=['idea'], model_override=deepcopy(PAIR))
        transition_tasks(self.root, ['idea'], 'unplanned', reason='Needs a deliberate commitment')
        lock = self.root / '.task-state.lock'
        lock.unlink()
        before = managed(self.root)
        expected = self.inspect('idea')
        for json_mode in (False, True):
            stdout, stderr = io.StringIO(), io.StringIO()
            args = ['--root', str(self.root), 'status', 'idea', '--dependencies']
            if json_mode:
                args.append('--json')
            with forbid_providers(), redirect_stdout(stdout), redirect_stderr(stderr):
                self.assertEqual(main(args), 0)
            self.assertEqual(stderr.getvalue(), '')
            if json_mode:
                envelope = json.loads(stdout.getvalue())
                self.assertTrue(envelope['ok'])
                self.assertEqual(envelope['data'], expected)
            else:
                self.assertIn('explicit planning commitment', stdout.getvalue())
                self.assertNotIn('Completion is currently allowed', stdout.getvalue())
        self.assertEqual(managed(self.root), before)
        self.assertFalse(lock.exists())

    def test_planned_hypothetical_readiness_matches_actual_completion_with_waits_and_policy(self):
        initialize(self.root, optional_groups=['90'])
        add_task(self.root, '01.01', title='Committed prerequisite')
        add_task(self.root, '02.01', title='Committed held dependent', requires=['01.01'])
        add_task(self.root, '90.01', title='Optional committed dependent', requires=['01.01'])
        change_state(self.root, 'defer', ident='02.01', reason='Wait for explicit review', indefinite=True)
        predicted = self.inspect('01.01', include_optional=True)['hypothetical_completion']
        self.assertTrue(predicted['allowed_now'])
        self.assertEqual([row['tasks'] for row in predicted['newly_prerequisite_ready_units']],
                         [['02.01'], ['90.01']])
        self.assertEqual([row['tasks'] for row in predicted['newly_selectable_units']], [['90.01']])
        done_task(self.root, '01.01', message='Actually finish the prerequisite')
        actual = Tracker(self.root, include_optional=True)
        self.assertTrue(actual.status('02.01')['prerequisite_ready'])
        self.assertFalse(actual.status('02.01')['selectable'])
        self.assertTrue(actual.status('90.01')['selectable'])
        self.assertEqual(actual.deferral('02.01')['mode'], 'indefinite')

    def test_fresh_reentry_reactivates_the_retained_prerequisite_without_completing_it(self):
        initialize(self.root)
        add_task(self.root, '01.01', title='Pending prerequisite')
        add_task(self.root, '02.01', title='Candidate', requires=['01.01'])
        transition_tasks(self.root, ['02.01'], 'rejected', reason='Not committed')
        self.assert_no_execution(self.inspect('02.01'))
        transition_tasks(self.root, ['02.01'], 'planned', reason='Fresh deliberate commitment',
                         placement={'02.01': 'group-only'})
        row = self.inspect('02.01')
        self.assertEqual(row['hypothetical_completion']['tasks'], ['02.01'])
        self.assertFalse(row['hypothetical_completion']['allowed_now'])
        self.assertEqual(row['hypothetical_completion']['blockers'], ['01.01'])
        self.assertEqual([edge['prerequisite'] for edge in row['prerequisites']], ['01.01'])
        self.assertFalse(Tracker(self.root).tasks['01.01'].done)
