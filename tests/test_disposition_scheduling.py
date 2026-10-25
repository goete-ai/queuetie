"""24.04: native planning decisions bound every implementation selection path.

Fixtures are created through real authoring/completion/transition operations.
No oracle planning events or synthetic completion evidence enter live state.
"""
from __future__ import annotations
from copy import deepcopy
from datetime import date
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from queuetie.disposition_operations import transition_tasks
from queuetie.errors import TaskError
from queuetie.notes import note_task
from queuetie.operations import add_task, change_state, done_task, edit_task, initialize
from queuetie.removal import remove_tasks
from queuetie.sequence_ops import change_sequence
from queuetie.tracker import Tracker
from queuetie.validation import check_project
from disposition_storage_support import PAIR, forbid_providers, managed
from model_units_support import scheduling_projection
from planner_reference import reference_plan
from test_deferrals import WaitingCase
from test_product import ProductCase, ROOT
from path_fixtures import located, within


REPORT_CASES = json.loads((Path(__file__).parent / 'fixtures/planning_dispositions/reports.json').read_text())['cases']
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


def ids(rows):
    return [ident for row in rows for ident in row['tasks']]


def withdraw(root, targets, disposition='unplanned', **kwargs):
    return transition_tasks(root, list(targets), disposition,
                            reason='Explicit retained planning decision.', **kwargs)[0]


class DispositionSchedulingTests(ProductCase):
    def assert_refused(self, call):
        before = managed(self.root)
        with self.assertRaises(TaskError):
            call()
        self.assertEqual(managed(self.root), before)

    def assert_scope(self, tracker, allowed, counts=(1, 2, 20)):
        allowed = set(allowed)
        self.assertLessEqual({i for members in tracker.pending_units().values() for i in members}, allowed)
        self.assertLessEqual(set(ids(tracker.ready_units())), allowed)
        for count in counts:
            with self.subTest(count=count):
                plan = tracker.plan(count)
                self.assertLessEqual(set(ids(plan['forecast'])), allowed)
                self.assertLessEqual(set(ids(plan['ready'])), allowed)
                self.assertLessEqual({row['task'] for row in plan['deferred']}, allowed)
                self.assertLessEqual(len(plan['forecast']), count)
                if plan['current'] is not None:
                    self.assertIn(plan['current']['task'], allowed)

    def mixed(self):
        initialize(self.root, optional_groups=['90'])
        for ident, priority in (('01.01', 50), ('01.02', 0), ('01.03', 0),
                                ('90.01', 0), ('90.02', 0), ('90.03', 0)):
            add_task(self.root, ident, title='Retain ' + ident, priority=priority,
                     aliases=['idea'] if ident == '01.02' else [],
                     model_override=deepcopy(PAIR) if ident == '01.02' else None)
        withdraw(self.root, ['01.02', '90.02'])
        withdraw(self.root, ['01.03', '90.03'], 'rejected')
        return Tracker(self.root)

    def test_mixed_optional_priority_and_all_forecast_paths_exclude_offplan(self):
        self.mixed()
        edit_task(self.root, 'idea', changes={'priority': 0, 'labels': ['urgent'],
                                            'title': 'Urgent retained review'})
        note_task(self.root, 'idea', message='A review note cannot commit implementation.')
        before = managed(self.root)
        with forbid_providers():
            for included in (False, True):
                tracker = Tracker(self.root, include_optional=included)
                allowed = {'01.01', '90.01'} if included else {'01.01'}
                self.assert_scope(tracker, allowed)
                plan = tracker.plan(20)
                self.assertEqual(set(ids(plan['forecast'])), allowed)
                self.assertEqual(plan['pending_tasks'], len(allowed))
                self.assertEqual(plan['total_pending_tasks'], 2)
                self.assertEqual(plan['optional_excluded_pending'], 0 if included else 1)
                self.assertEqual((plan['review_count'], plan['rejected_count']), (2, 2))
                self.assertEqual(tracker.next_task()['task'], '01.01')
                for ident in ('01.02', '01.03', '90.02', '90.03'):
                    row = tracker.status(ident)
                    self.assertFalse(row['selectable'])
                    self.assertEqual(row['status'], tracker.tasks[ident].disposition)
                    self.assertFalse(row['complete'])
        self.assertEqual(managed(self.root), before)
        for command in (('plan', '--ready', '--json'), ('plan', '--json'),
                        ('plan', '--ready', '--include-optional', '--json')):
            data = json.loads(self.cli(*command).stdout)['data']
            rows = data if isinstance(data, list) else data['forecast']
            self.assertLessEqual(set(ids(rows)), {'01.01', '90.01'})
        self.assertEqual(self.cli('plan', '--id').stdout, '01.01\n')
        self.assertEqual(self.cli('plan', '--id', '--include-optional').stdout, '90.01\n')
        self.assertEqual(self.cli('next', '--id', '--include-optional').stdout, '01.01\n')
        self.assertEqual(managed(self.root), before)

    def test_offplan_cannot_be_selected_deferred_completed_or_attached_even_with_opt_in(self):
        self.mixed()
        change_sequence(self.root, 'add', 'delivery', title='Retained delivery')
        for ident in ('idea', '01.03', '90.02', '90.03'):
            for included in (False, True):
                with self.subTest(ident=ident, included=included):
                    self.assert_refused(lambda: change_state(self.root, 'select', ident=ident,
                        reason='Priority and an explicit reason do not make a commitment.', include_optional=included))
                    self.assert_refused(lambda: change_state(self.root, 'defer', ident=ident,
                        reason='Not a planned hold.', indefinite=True, include_optional=included))
                    self.assert_refused(lambda: done_task(self.root, ident,
                        message='This must not become completion evidence.', include_optional=included))
            self.assert_refused(lambda: change_sequence(self.root, 'edit', 'delivery',
                                                         items=[Tracker(self.root).resolve_id(ident)]))
        self.assertEqual(Tracker(self.root).state.get('completions', {}), {})

    def test_offplan_only_empty_streams_truthful_status_and_no_implicit_publication(self):
        initialize(self.root)
        add_task(self.root, '01.01', title='Review me')
        add_task(self.root, '01.02', title='Keep rejection')
        withdraw(self.root, ['01.01'])
        withdraw(self.root, ['01.02'], 'rejected')
        before = managed(self.root)
        for included in (False, True):
            tracker = Tracker(self.root, include_optional=included)
            self.assert_scope(tracker, set(), counts=(1, 2, 100))
            result = tracker.next_task()
            self.assertEqual(result['selection_status'], 'no-planned-work')
            self.assertIsNone(result['task'])
            self.assertEqual((result['review_count'], result['rejected_count']), (1, 1))
            for count in (1, 2, 100):
                plan = tracker.plan(count)
                self.assertEqual(plan['pending_tasks'], 0)
                self.assertEqual(plan['total_pending_tasks'], 0)
                self.assertEqual(plan['optional_excluded_pending'], 0)
                self.assertEqual(plan['forecast'], [])
                self.assertEqual(plan['deferred'], [])
                self.assertEqual(plan['ready'], [])
                self.assertEqual(plan['queue_status'], 'no-planned-work')
                self.assertEqual(plan['after_forecast'], 'no-planned-work')
        for command in (('next', '--id'), ('plan', '--id'),
                        ('next', '--id', '--include-optional'), ('plan', '--id', '--include-optional')):
            result = self.cli(*command)
            self.assertEqual(result.stdout, 'no_task\n')
            self.assertEqual(result.stderr, '')
        for command in (('next', '--json'), ('plan', '--id', '--json')):
            envelope = json.loads(self.cli(*command).stdout)
            self.assertTrue(envelope['ok'])
            self.assertEqual(envelope['exit_code'], 0)
            self.assertEqual((envelope['data']['review_count'], envelope['data']['rejected_count']), (1, 1))
        self.assertEqual(json.loads(self.cli('plan', '--ready', '--json').stdout)['data'], [])
        summary = json.loads(self.cli('status', '--json').stdout)['data']
        self.assertEqual(summary['pending'], 2)  # lifecycle, not implementation scope
        self.assertEqual(summary['planned_pending_tasks'], 0)
        for command in (('status',), ('next',), ('plan',), ('plan', '--ready')):
            human = self.cli(*command).stdout.lower()
            self.assertRegex(human, r'no (?:authorized )?planned|no-planned-work')
            self.assertNotIn('all work implemented', human)
        self.assertRegex((self.root / 'TODO.md').read_text().lower(), r'no (?:authorized )?planned|no-planned-work')
        self.assertEqual(managed(self.root), before)

    def test_only_optional_planned_work_does_not_miscount_review_as_excluded_work(self):
        initialize(self.root, optional_groups=['90'])
        add_task(self.root, '01.01', title='Review')
        add_task(self.root, '90.01', title='Optional commitment')
        withdraw(self.root, ['01.01'])
        plan = Tracker(self.root).plan()
        self.assertEqual((plan['pending_tasks'], plan['total_pending_tasks'], plan['optional_excluded_pending']), (0, 1, 1))
        self.assertEqual(plan['review_count'], 1)
        self.assertEqual(self.cli('plan', '--id').stdout, 'no_task\n')
        self.assertEqual(self.cli('next', '--id').stdout, 'no_task\n')
        self.assertEqual(self.cli('next', '--id', '--include-optional').stdout, '90.01\n')
        self.assertEqual(Tracker(self.root, include_optional=True).plan()['pending_tasks'], 1)

    def test_empty_and_completed_planned_trackers_keep_existing_completion_contract(self):
        initialize(self.root)
        self.assertEqual(Tracker(self.root).next_task()['selection_status'], 'complete')
        self.assertEqual(Tracker(self.root).plan()['queue_status'], 'drained')
        add_task(self.root, '01.01', title='Actually implemented')
        done_task(self.root, '01.01', message='Real successful evidence.')
        all_done = Tracker(self.root)
        self.assertEqual(all_done.next_task()['selection_status'], 'complete')
        self.assertEqual(all_done.plan()['after_forecast'], 'complete')
        self.assertNotIn('review_count', all_done.next_task())
        add_task(self.root, '01.02', title='Remaining review')
        withdraw(self.root, ['01.02'])
        mixed = Tracker(self.root)
        self.assertEqual(mixed.next_task()['selection_status'], 'no-planned-work')
        self.assertEqual(mixed.plan()['pending_tasks'], 0)
        self.assertEqual(len(mixed.state['completions']['01.01']), 1)
        self.assertFalse(mixed.tasks['01.02'].done)

    def test_planned_hold_remains_strict_next_error_and_only_fallback_candidate(self):
        initialize(self.root)
        add_task(self.root, '01.01', title='Review before strict head', priority=0)
        add_task(self.root, '01.02', title='Planned held head', priority=1000)
        add_task(self.root, '01.03', title='Never implement', priority=0)
        withdraw(self.root, ['01.01'])
        withdraw(self.root, ['01.03'], 'rejected')
        change_state(self.root, 'defer', ident='01.02', reason='Explicit planned hold.', indefinite=True)
        before = managed(self.root)
        tracker = Tracker(self.root)
        self.assert_scope(tracker, {'01.02'}, counts=(1, 3, 100))
        self.assertEqual(ids(tracker.plan(100)['forecast']), ['01.02'])
        self.assertTrue(tracker.plan(1)['forecast'][0]['fallback'])
        with self.assertRaises(TaskError) as error:
            tracker.next_task()
        self.assertEqual(error.exception.details['task'], '01.02')
        self.assertEqual(error.exception.details['selection_status'], 'deferred')
        strict = self.cli('next', '--id', expected=2)
        self.assertEqual(strict.stdout, '')
        advisory = self.cli('plan', '--id')
        self.assertEqual(advisory.stdout, '01.02\n')
        self.assertIn('Deferred candidate', advisory.stderr)
        self.assertEqual(managed(self.root), before)

    def test_offplan_prefix_does_not_hide_a_blocked_planned_strict_head(self):
        initialize(self.root)
        for ident in ('01.01', '02.01', '03.01'):
            add_task(self.root, ident, title='Retain ' + ident)
        edit_task(self.root, '02.01', changes={'requires': ['03.01']})
        withdraw(self.root, ['01.01'])
        tracker = Tracker(self.root)
        self.assertEqual(ids(tracker.plan(100)['forecast']), ['03.01', '02.01'])
        before = managed(self.root)
        with self.assertRaises(TaskError) as error:
            tracker.next_task()
        self.assertEqual(error.exception.details['task'], '02.01')
        self.assertEqual(error.exception.details['selection_status'], 'blocked')
        result = self.cli('next', '--id', expected=2)
        self.assertEqual(result.stdout, '')
        self.assertIn('02.01', result.stderr)
        self.assertEqual(self.cli('plan', '--id').stdout, '03.01\n')
        self.assertEqual(managed(self.root), before)

    def test_withdrawal_preserves_unrelated_current_selection_and_clears_only_named_current(self):
        self.setup_tasks()
        change_state(self.root, 'select', ident='01.02', reason='Independent current work.')
        current = deepcopy(Tracker(self.root).state['current'])
        withdraw(self.root, ['01.01'])
        tracker = Tracker(self.root)
        self.assertEqual(tracker.active()['task'], '01.02')
        self.assertEqual(tracker.state['current'], current)
        self.assertEqual(tracker.plan(1)['current']['task'], '01.02')
        self.assertEqual(tracker.next_task()['task'], '01.02')
        self.assertEqual(self.cli('next', '--id').stdout, '01.02\n')
        self.assert_refused(lambda: withdraw(self.root, ['01.02'], 'rejected'))
        selections = deepcopy(tracker.state['selections'])
        withdraw(self.root, ['01.02'], 'rejected', actions={'clear_selection': ['01.02']})
        tracker = Tracker(self.root)
        self.assertIsNone(tracker.active())
        self.assertIsNone(tracker.plan()['current'])
        self.assertEqual(tracker.state['selections'], selections)
        self.assertEqual(tracker.next_task()['selection_status'], 'no-planned-work')

    def test_diamond_withdrawal_keeps_raw_requirements_and_never_satisfies_planned_dependants(self):
        initialize(self.root)
        add_task(self.root, '01.01', title='Prerequisite')
        add_task(self.root, '01.02', title='Left', requires=['01.01'])
        add_task(self.root, '01.03', title='Right', after=['01.01'])
        add_task(self.root, '01.04', title='Join', requires=['01.02', '01.03'])
        add_task(self.root, '02.01', title='Independent')
        self.assert_refused(lambda: withdraw(self.root, ['01.01'], 'rejected'))
        self.assert_refused(lambda: withdraw(self.root, ['01.01', '01.02', '01.03'], 'rejected'))
        original = deepcopy({ident: task.metadata for ident, task in Tracker(self.root).tasks.items()})
        diamond = ['01.01', '01.02', '01.03', '01.04']
        withdraw(self.root, diamond, 'rejected')
        tracker = Tracker(self.root)
        self.assert_scope(tracker, {'02.01'})
        self.assertEqual(tracker.next_task()['task'], '02.01')
        for ident in diamond:
            self.assertEqual(tracker.tasks[ident].metadata['requires'], original[ident]['requires'])
            self.assertEqual(tracker.tasks[ident].metadata['after'], original[ident]['after'])
            self.assertEqual(tracker.edges[ident], {})
        self.assert_refused(lambda: transition_tasks(self.root, ['01.04'], 'planned',
            reason='Incomplete recommitment.', placement={'01.04': 'group-only'}))
        transition_tasks(self.root, diamond, 'planned', reason='Explicit complete recommitment.',
                         placement={ident: 'group-only' for ident in diamond})
        forecast = ids(Tracker(self.root).plan(100)['forecast'])
        self.assertLess(forecast.index('01.01'), forecast.index('01.02'))
        self.assertLess(forecast.index('01.01'), forecast.index('01.03'))
        self.assertLess(forecast.index('01.02'), forecast.index('01.04'))
        self.assertLess(forecast.index('01.03'), forecast.index('01.04'))

    def test_dormant_raw_cycle_is_not_executable_and_cannot_be_recommitted(self):
        self.setup_tasks()
        withdraw(self.root, ['01.01', '01.02'])
        edit_task(self.root, '01.01', changes={'requires': ['01.02']})
        edit_task(self.root, '01.02', changes={'requires': ['01.01']})
        tracker = Tracker(self.root)
        self.assert_scope(tracker, set())
        self.assertEqual(tracker.next_task()['selection_status'], 'no-planned-work')
        self.assert_refused(lambda: transition_tasks(self.root, ['01.01', '01.02'], 'planned',
            reason='Must reject this live cycle.', placement={'01.01': 'group-only', '01.02': 'group-only'}))
        check_project(tracker, generated=True)

    def test_parent_child_commitments_are_independent(self):
        initialize(self.root)
        add_task(self.root, '01.01', title='Organizational parent')
        add_task(self.root, '01.01.01', title='Committed child', parent='01.01')
        withdraw(self.root, ['01.01'])
        tracker = Tracker(self.root)
        self.assertEqual(tracker.tasks['01.01.01'].parent, '01.01')
        self.assertEqual(ids(tracker.plan()['forecast']), ['01.01.01'])
        self.assertEqual(tracker.next_task()['task'], '01.01.01')
        withdraw(self.root, ['01.01.01'], 'rejected')
        transition_tasks(self.root, ['01.01.01'], 'planned', reason='Commit only the child.',
                         placement={'01.01.01': 'group-only'})
        self.assertEqual(Tracker(self.root).tasks['01.01'].disposition, 'unplanned')
        self.assertEqual(ids(Tracker(self.root).plan()['forecast']), ['01.01.01'])

    def test_complete_joint_unit_withdrawal_preserves_identity_and_excludes_every_member(self):
        initialize(self.root)
        add_task(self.root, '01.01', title='Pair first', unit='pair')
        add_task(self.root, '01.02', title='Pair second', unit='pair')
        add_task(self.root, '02.01', title='Independent')
        self.assert_refused(lambda: withdraw(self.root, ['01.01']))
        withdraw(self.root, ['01.01', '01.02'])
        tracker = Tracker(self.root)
        self.assertEqual(tracker.units['unit:pair'], ['01.01', '01.02'])
        self.assert_scope(tracker, {'02.01'})
        self.assertEqual(ids(tracker.plan(20)['forecast']), ['02.01'])
        self.assertEqual(tracker.next_task()['task'], '02.01')
        transition_tasks(self.root, ['01.01', '01.02'], 'planned', reason='Commit the whole unit.',
                         placement={'01.01': 'group-only', '01.02': 'group-only'})
        self.assertEqual(Tracker(self.root).plan(1)['forecast'][0]['tasks'], ['01.01', '01.02'])

    def test_effective_group_gates_exclude_offplan_and_never_auto_accept_empty_scope(self):
        initialize(self.root)
        for ident in ('01.01', '01.02', '01.03', 'G01.1', 'G01.2'):
            add_task(self.root, ident, title='Retain ' + ident)
        actions = {'acknowledge_gates': ['G01.1', 'G01.2']}
        withdraw(self.root, ['01.02'], actions=actions)
        withdraw(self.root, ['01.03'], 'rejected', actions=actions)
        tracker = Tracker(self.root)
        self.assertEqual(set(tracker.edges['G01.1']), {'01.01'})
        self.assertEqual(set(tracker.edges['G01.2']), {'01.01', 'G01.1'})
        self.assertEqual(ids(tracker.plan(20)['forecast']), ['01.01', 'G01.1', 'G01.2'])
        journal = tracker.config.done.read_bytes()
        withdraw(self.root, ['01.01'], actions=actions)
        tracker = Tracker(self.root)
        self.assertFalse(tracker.tasks['G01.1'].done)
        self.assertFalse(tracker.tasks['G01.2'].done)
        self.assertEqual(tracker.edges['G01.1'], {})
        self.assertEqual(set(tracker.edges['G01.2']), {'G01.1'})
        self.assertEqual(ids(tracker.plan(20)['forecast']), ['G01.1', 'G01.2'])
        self.assertEqual(tracker.config.done.read_bytes(), journal)
        self.assert_refused(lambda: withdraw(self.root, ['G01.1']))
        self.assert_refused(lambda: transition_tasks(self.root, ['G01.1'], 'planned'))
        done_task(self.root, 'G01.1', message='Explicit acceptance of the current empty scope.')
        self.assertEqual(ids(Tracker(self.root).plan(20)['forecast']), ['G01.2'])
        self.assertTrue(all(not Tracker(self.root).tasks[i].done for i in ('01.01', '01.02', '01.03')))

    def test_sequence_neighbors_and_cross_group_closure_keep_only_committed_scope(self):
        initialize(self.root)
        for ident in ('01.01', '01.02', '02.01', 'G01.1', 'G02.1'):
            add_task(self.root, ident, title='Retain ' + ident)
        change_sequence(self.root, 'add', 'delivery', title='Cross-group closure',
                        items=['01.01', '01.02', '02.01', 'G02.1'])
        journal = (self.root / 'DONE.md').read_bytes()
        self.assert_refused(lambda: withdraw(self.root, ['01.02'], actions={'acknowledge_gates': ['G01.1', 'G02.1']}))
        withdraw(self.root, ['01.02'], actions={'detach': ['01.02'], 'acknowledge_gates': ['G01.1', 'G02.1']})
        tracker = Tracker(self.root)
        self.assertEqual(tracker.sequences['delivery'].items, ('01.01', '02.01', 'G02.1'))
        self.assertEqual(tracker.edges['02.01']['01.01'], ['sequence delivery'])
        self.assertNotIn('01.02', tracker.edges['G01.1'])
        self.assertFalse(tracker.sequence_status('delivery')['closure']['closed'])
        self.assertFalse(tracker.tasks['G02.1'].done)
        self.assert_scope(tracker, {'01.01', '02.01', 'G01.1', 'G02.1'})
        self.assertEqual((self.root / 'DONE.md').read_bytes(), journal)
        done_task(self.root, '01.01', message='First retained delivery implemented.')
        done_task(self.root, '02.01', message='Second retained delivery implemented.')
        self.assertFalse(Tracker(self.root).sequence_status('delivery')['closure']['closed'])
        done_task(self.root, 'delivery', sequence=True, message='Explicit closure of retained scope.')
        self.assertTrue(Tracker(self.root).sequence_status('delivery')['closure']['closed'])
        self.assertFalse(Tracker(self.root).tasks['01.02'].done)

    def test_empty_sequence_remains_empty_without_delivery_completion(self):
        initialize(self.root)
        add_task(self.root, '01.01', title='Only step')
        change_sequence(self.root, 'add', 'delivery', title='Empty after withdrawal', items=['01.01'])
        before = (self.root / 'DONE.md').read_bytes()
        withdraw(self.root, ['01.01'], 'rejected', actions={'detach': ['01.01']})
        tracker = Tracker(self.root)
        self.assertEqual(tracker.sequences['delivery'].items, ())
        self.assertEqual(tracker.sequence_status('delivery')['status'], 'empty')
        self.assertEqual(tracker.next_task()['selection_status'], 'no-planned-work')
        self.assertEqual((self.root / 'DONE.md').read_bytes(), before)
        self.assert_refused(lambda: done_task(self.root, 'delivery', sequence=True, message='Cannot close an empty sequence.'))

    def test_frozen_report_worlds_project_through_real_runtime_events(self):
        for case in REPORT_CASES:
            with self.subTest(case=case['id']), tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                world, expected = case['world'], case['expected']
                initialize(root, optional_groups=world['optional_groups'])
                for task in world['tasks']:
                    add_task(root, task['id'], title=task['title'], priority=task.get('priority', 100))
                for task in world['tasks']:
                    ident = task['id']
                    if task['complete']:
                        done_task(root, ident, message='Actual fixture setup completion.', include_optional=True)
                    disposition = task.get('disposition', 'planned')
                    if disposition != 'planned':
                        group = ident.split('.')[0]
                        gates = [t['id'] for t in world['tasks'] if t['id'].startswith('G' + group + '.')]
                        withdraw(root, [ident], disposition, actions={'acknowledge_gates': gates})
                    if task.get('removed'):
                        remove_tasks(root, [ident])
                tracker = Tracker(root, include_optional=case['id'] == 'offplan_optional_included')
                before = managed(root)
                plan = tracker.plan(100)
                if 'implementation_candidates' in expected:
                    self.assertEqual(ids(plan['forecast']), expected['implementation_candidates'])
                if 'planned_pending' in expected:
                    self.assertEqual([i for members in tracker.pending_units().values() for i in members], expected['planned_pending'])
                if expected.get('off_plan_only'):
                    self.assertEqual(tracker.next_task()['selection_status'], 'no-planned-work')
                for gate, members in expected.get('effective_gate_members', {}).items():
                    self.assertEqual([i for i, kinds in tracker.edges[gate].items() if 'group implementation' in kinds], members)
                    self.assertFalse(tracker.tasks[gate].done)
                if 'review' in expected:
                    self.assertEqual(plan.get('review_count', 0), len(expected['review']))
                if 'rejected' in expected:
                    self.assertEqual(plan.get('rejected_count', 0), len(expected['rejected']))
                check_project(tracker, generated=True, strict_evidence=True)
                self.assertEqual(managed(root), before)


class DispositionWaitingSchedulingTests(WaitingCase):
    def test_date_wait_cancellation_never_resurfaces_offplan_before_or_after_expiry(self):
        self.setup_tasks()
        change_state(self.root, 'defer', ident='01.01', reason='Original date hold.', until='2000-01-01')
        change_state(self.root, 'defer', ident='01.02', reason='Planned future hold.', until='9999-12-31')
        withdraw(self.root, ['01.01'], actions={'cancel_deferrals': ['01.01']})
        before = managed(self.root)
        for today in (date(1999, 12, 31), date(2000, 1, 1), date(2030, 1, 1)):
            tracker = Tracker(self.root, _today=today)
            self.assertIsNone(tracker.deferral('01.01'))
            self.assertEqual(ids(tracker.plan(100)['forecast']), ['01.02'])
            self.assertTrue(tracker.plan(100)['forecast'][0]['fallback'])
            self.assertEqual([row['task'] for row in tracker.plan()['deferred']], ['01.02'])
        self.assertEqual(managed(self.root), before)
        retained = Tracker(self.root).status('01.01', history=True)['deferral_history']
        self.assertEqual([event['operation'] for event in retained], ['defer', 'undefer'])

    def test_real_commit_wait_expiry_promotes_only_planned_work(self):
        self.with_git()
        self.setup_tasks()
        self.defer('01.01', interval=1)
        self.defer('01.02', interval=2)
        withdraw(self.root, ['01.01'], 'rejected', actions={'cancel_deferrals': ['01.01']})
        events = deepcopy(Tracker(self.root).state['planning_events'])
        for _ in range(2):
            self.commit()
        tracker = Tracker(self.root)
        before = managed(self.root)
        self.assertEqual(tracker.deferral('01.02')['state'], 'reconsider now')
        self.assertIsNone(tracker.deferral('01.01'))
        self.assertEqual(ids(tracker.plan(100)['forecast']), ['01.02'])
        self.assertFalse(tracker.plan(100)['forecast'][0]['fallback'])
        self.assertEqual(tracker.next_task()['task'], '01.02')
        self.assertEqual(self.cli('plan', '--id').stdout, '01.02\n')
        self.assertEqual(self.cli('next', '--id').stdout, '01.02\n')
        self.assertEqual(managed(self.root), before)
        self.assertEqual(tracker.state['planning_events'], events)


class AllPlannedDispositionParityTests(WaitingCase):
    def test_all_planned_semantics_match_frozen_scan_reference_and_legacy_order(self):
        initialize(self.root, optional_groups=['90'])
        add_task(self.root, '01.01', title='First', priority=9)
        add_task(self.root, '01.02', title='Second', priority=0)
        add_task(self.root, 'G01.1', title='Acceptance')
        add_task(self.root, '02.01', title='Pair first', unit='pair', requires=['G01.1'])
        add_task(self.root, '02.02', title='Pair second', unit='pair')
        add_task(self.root, '03.01', title='Held branch', priority=1)
        add_task(self.root, '90.01', title='Optional', priority=0)
        change_sequence(self.root, 'add', 'delivery', title='Retained sequence', items=['01.01', '01.02', 'G01.1'])
        change_state(self.root, 'defer', ident='03.01', reason='Existing planned hold.', indefinite=True)
        # Exact legacy ordering was verified against the supplied 24.03 package;
        # the maintained test has no dependency on an external release ZIP.
        for included, expected in ((False, [['01.01'], ['01.02'], ['G01.1'], ['02.01', '02.02'], ['03.01']]),
                                   (True, [['90.01'], ['01.01'], ['01.02'], ['G01.1'], ['02.01', '02.02'], ['03.01']])):
            tracker = Tracker(self.root, include_optional=included)
            before = managed(self.root)
            for count in (1, 2, 5, 100):
                self.assertEqual(scheduling_projection(tracker.plan(count)),
                                 scheduling_projection(reference_plan(tracker, count)))
            self.assertEqual([row['tasks'] for row in tracker.plan(100)['forecast']], expected)
            self.assertEqual(tracker.next_task()['task'], '01.01')
            self.assertEqual(managed(self.root), before)
        done_task(self.root, '01.01', message='Actual legacy-compatible completion.')
        done_task(self.root, '01.02', message='Second legacy-compatible completion.')
        done_task(self.root, 'G01.1', message='Explicit legacy-compatible gate acceptance.')
        done_task(self.root, '02.01', message='One joint member complete.')
        tracker = Tracker(self.root)
        self.assertEqual(tracker.plan(1)['forecast'][0]['tasks'], ['02.02'])
        self.assertEqual(scheduling_projection(tracker.plan(100)), scheduling_projection(reference_plan(tracker, 100)))


class DispositionSchedulingIntegrationTests(ProductCase):
    def test_source_interpreter_scheduling_workflow(self):
        from disposition_scheduling_scenario import run_scenario
        report = run_scenario(sys.executable, self.root / 'source acceptance',
                              env=dict(os.environ, PYTHONPATH=str(ROOT / 'src')))
        self.assertTrue(report['passed'])
        self.assertIn(str(ROOT / 'src'), report['api_origin'])

    def test_fresh_and_reused_wrapper_interpreter_scheduling_workflow(self):
        from disposition_scheduling_scenario import run_scenario
        sys.path.insert(0, str(ROOT / 'scripts'))
        from release_support import clean_environment, copy_sources
        source = self.root / 'source with spaces'
        copy_sources(ROOT, source)
        env = clean_environment(python=sys.executable)
        wrapper = source / 'queuetie'
        result = subprocess.run([str(wrapper), '--version'], cwd=self.root, env=env,
                                text=True, capture_output=True, timeout=90)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        python = source / '.venv/bin/python'
        marker = source / '.venv/.queuetie-bootstrap.json'
        stamp = marker.read_bytes(), marker.stat().st_mtime_ns
        for name in ('fresh acceptance', 'reused acceptance'):
            # The wrapper supplies checkout sources through PYTHONPATH; the
            # bootstrap interpreter deliberately contains no installed package.
            report = run_scenario(python, self.root / name,
                                  env=dict(env, PYTHONPATH=str(source / 'src')))
            self.assertTrue(report['passed'])
            self.assertEqual(report['interpreter'], located(python))
            self.assertTrue(within(report['api_origin'], source / 'src'), report['api_origin'])
            result = subprocess.run([str(wrapper), '--version'], cwd=self.root, env=env,
                                    text=True, capture_output=True, timeout=90)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertEqual(result.stderr, '')
            self.assertEqual((marker.read_bytes(), marker.stat().st_mtime_ns), stamp)
