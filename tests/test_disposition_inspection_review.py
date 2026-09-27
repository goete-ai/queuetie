"""Independent adversarial review of planning-inspection evidence boundaries."""
from __future__ import annotations

from copy import deepcopy

from queuetie.disposition_operations import transition_tasks
from queuetie.lifecycle import restore_task
from queuetie.operations import add_task, done_task, edit_task
from queuetie.removal import remove_tasks
from queuetie.tracker import Tracker
from disposition_storage_support import PAIR, forbid_providers, managed, store
from test_product import ProductCase


class DispositionInspectionReviewTests(ProductCase):
    def setUp(self):
        super().setUp()
        self.setup_tasks()

    def reports(self, tracker, ident='01.01'):
        """Independent public projections of the same captured identity."""
        return {
            'detail': tracker.status(ident),
            'context': tracker.status(ident, context=True),
            'dependencies': tracker.status(ident, dependencies=True),
            'history': tracker.status(ident, history=True),
            'tree': next(row for row in tracker.tree()['items'] if row['task'] == ident),
            'inventory': next(row for row in tracker.inventory()['items'] if row['task'] == ident),
        }

    def test_mixed_noop_and_amendment_keep_each_id_actual_decision_in_every_projection(self):
        _, first = transition_tasks(self.root, ['01.01'], 'rejected', reason='First rejection café')
        _, second = transition_tasks(self.root, ['01.01', '01.02'], 'rejected', reason='Second rejection 雪')
        tracker = Tracker(self.root)
        with forbid_providers():
            for view, row in self.reports(tracker).items():
                with self.subTest(view=view):
                    self.assertEqual(row['disposition'], 'rejected')
                    self.assertEqual(row['planning_decision']['operation_id'], first['event']['operation_id'])
                    self.assertEqual(row['planning_decision']['reason'], 'First rejection café')
            _, amended = transition_tasks(self.root, ['01.01', '01.02'], 'rejected',
                                          reason='Second rejection 雪', amend_reason=True)
            tracker = Tracker(self.root)
            history = tracker.status('01.01', history=True)
            other = tracker.status('01.02', history=True)
        self.assertEqual([event['applied'] for event in history['planning_history']], [True, False, True])
        self.assertEqual([event['applied'] for event in other['planning_history']], [True, False])
        self.assertEqual(history['planning_decision']['operation_id'], amended['event']['operation_id'])
        self.assertEqual(other['planning_decision']['operation_id'], second['event']['operation_id'])
        self.assertTrue(all(event['completion_evidence'] is False for event in history['planning_history']))
        remove_tasks(self.root, ['01.01'])
        archived = Tracker(self.root).status('01.01', history=True)
        self.assertEqual(archived['disposition'], 'rejected')
        self.assertEqual(archived['planning_decision']['operation_id'], amended['event']['operation_id'])
        restore_task(self.root, '01.01')
        restored = Tracker(self.root).status('01.01', history=True)
        self.assertEqual(restored['planning_history'], history['planning_history'])
        self.assertEqual(restored['planning_decision'], history['planning_decision'])

    def test_nested_planning_fields_are_detached_across_cached_projection_reads(self):
        transition_tasks(self.root, ['01.01'], 'unplanned', reason='Retained reason')
        tracker = Tracker(self.root)
        before_files = managed(self.root)
        before_state = deepcopy(tracker.state)
        with forbid_providers():
            expected = self.reports(tracker)
            for view in expected:
                row = self.reports(tracker)[view]
                decision = row['planning_decision']
                decision['change']['after'] = 'rejected'
                decision['reason'] = 'Changed caller copy'
                decision['cycle_context']['cycles'].append('not-a-real-cycle')
                if view == 'history':
                    row['planning_history'][0]['source_context']['postconditions']['01.01']['complete'] = True
                if view == 'context':
                    row['members'][0]['planning_decision']['reason'] = 'Changed nested context copy'
                with self.subTest(view=view):
                    self.assertEqual(self.reports(tracker), expected)
        self.assertEqual(tracker.state, before_state)
        self.assertEqual(managed(self.root), before_files)

    def test_late_first_inspection_uses_captured_decisions_after_disk_changes(self):
        _, first = transition_tasks(self.root, ['01.01'], 'unplanned', reason='Captured review reason')
        captured = Tracker(self.root)
        old_files = deepcopy(captured._files)
        transition_tasks(self.root, ['01.01'], 'rejected', reason='Later live decision')
        remove_tasks(self.root, ['01.01'])
        before = managed(self.root)
        with forbid_providers():
            for view, row in self.reports(captured).items():
                with self.subTest(view=view):
                    self.assertEqual(row['disposition'], 'unplanned')
                    self.assertEqual(row['planning_decision']['operation_id'], first['event']['operation_id'])
                    self.assertEqual(row['planning_decision']['reason'], 'Captured review reason')
            current = Tracker(self.root).status('01.01', history=True)
        self.assertEqual(current['disposition'], 'rejected')
        self.assertEqual(current['status'], 'removed')
        self.assertEqual(current['planning_decision']['reason'], 'Later live decision')
        self.assertEqual(captured._files, old_files)
        self.assertEqual(managed(self.root), before)

    def test_removed_parent_alias_and_composed_archive_filters_keep_full_counts(self):
        edit_task(self.root, '01.01', changes={'aliases': ['former-parent']})
        for ident in ('02.01', '02.02', '02.03'):
            add_task(self.root, ident, title='Retained child ' + ident, parent='former-parent',
                     labels=['Review'], model_override=deepcopy(PAIR))
        transition_tasks(self.root, ['02.01'], 'unplanned', reason='Still under review')
        transition_tasks(self.root, ['02.02', '02.03'], 'rejected', reason='Retained decisions')
        remove_tasks(self.root, ['02.01', '02.02', '02.03'])
        remove_tasks(self.root, ['former-parent'])
        before = managed(self.root)
        with forbid_providers():
            tracker = Tracker(self.root)
            args = dict(parents=['former-parent'], dispositions=['rejected'], states=['removed'],
                        providers=[PAIR['provider']], labels=['REVIEW'], sort='id', limit=1)
            first = tracker.inventory(**args)
            second = tracker.inventory(**args, offset=1)
            exhausted = tracker.inventory(**args, offset=2)
        self.assertEqual(first['filters']['parents'], ['01.01'])
        self.assertEqual(first['filters']['dispositions'], ['rejected'])
        self.assertEqual([row['task'] for row in first['items']], ['02.02'])
        self.assertEqual([row['task'] for row in second['items']], ['02.03'])
        self.assertEqual(exhausted['items'], [])
        for report in (first, second, exhausted):
            self.assertEqual((report['total'], report['matched']), (5, 2))
            self.assertEqual(report['disposition_counts'], {'planned': 1, 'unplanned': 0, 'rejected': 0})
            self.assertEqual(report['removed_disposition_counts'], {'planned': 1, 'unplanned': 1, 'rejected': 2})
            self.assertEqual(report['matched_disposition_counts'], {'planned': 0, 'unplanned': 0, 'rejected': 0})
            self.assertEqual(report['matched_removed_disposition_counts'], {'planned': 0, 'unplanned': 0, 'rejected': 2})
        self.assertEqual(first['next_offset'], 1)
        self.assertIsNone(second['next_offset'])
        self.assertIsNone(exhausted['next_offset'])
        for row in first['items'] + second['items']:
            self.assertEqual(row['parent'], '01.01')
            self.assertEqual(row['status'], 'removed')
            self.assertFalse(row['selectable'])
            self.assertEqual(row['delivery_membership'], {'group_gates': [], 'sequence': None})
        self.assertEqual(managed(self.root), before)

    def test_impact_keeps_legacy_offplan_completion_separate_from_commitment(self):
        done_task(self.root, '01.01', message='Captured completed work')
        store(self.root, 'rejected')
        tracker = Tracker(self.root)
        before = managed(self.root)
        state = deepcopy(tracker.state)
        with forbid_providers():
            report = tracker.reopen_impact('01.01')
        self.assertEqual(report['disposition'], 'rejected')
        self.assertEqual(report['state'], 'done')
        self.assertTrue(report['complete'])
        self.assertIsNone(report['planning_decision'])
        self.assertEqual(report['delivery_membership'], {'group_gates': [], 'sequence': None})
        self.assertEqual(report['affected'], [])
        self.assertEqual(report['required_also'], [])
        self.assertEqual(tracker.state, state)
        self.assertEqual(managed(self.root), before)

    def test_impact_planned_affected_rows_keep_detached_decisions_and_same_correction_set(self):
        transition_tasks(self.root, ['01.01', '01.02'], 'unplanned', reason='Consider the whole proposal')
        transition_tasks(self.root, ['01.01', '01.02'], 'planned', reason='Commit both items',
                         placement={'01.01': 'group-only', '01.02': 'group-only'})
        edit_task(self.root, '01.02', changes={'requires': ['01.01']})
        for ident in ('01.01', '01.02'):
            done_task(self.root, ident, message='Completed ' + ident)
        tracker = Tracker(self.root)
        before = managed(self.root)
        state = deepcopy(tracker.state)
        with forbid_providers():
            expected = tracker.reopen_impact('01.01')
            report = tracker.reopen_impact('01.01')
            self.assertEqual(report['required_also'], ['01.02'])
            self.assertEqual(report['pending_dependants'], [])
            for row in (report, *report['affected']):
                self.assertEqual(row['disposition'], 'planned')
                self.assertEqual(row['state'], 'done')
                self.assertTrue(row['complete'])
                self.assertEqual(row['planning_decision']['task'], row['task'])
                self.assertEqual(row['planning_decision']['reason'], 'Commit both items')
                row['planning_decision']['change']['after'] = 'rejected'
                row['planning_decision']['cycle_context']['cycles'].append('caller copy')
                row['delivery_membership']['group_gates'].append('G99.1')
            self.assertEqual(tracker.reopen_impact('01.01'), expected)
        self.assertEqual(tracker.state, state)
        self.assertEqual(managed(self.root), before)
