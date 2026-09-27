"""24.04: dormant review identities cannot affect the live delivery frontier.

The comparison fixture contains only planned delivery definitions. Inserting
retained off-plan identities into another real parsed catalogue must leave every
delivery decision unchanged, even with old storage-only waits and selections.
"""
from copy import deepcopy
import html
import json
from pathlib import Path
import random
import re
import tempfile
import unittest

from hardening_support import definition, sequence, staged
from model_units_support import scheduling_projection
from planner_reference import reference_plan
from test_planner_frontier import waiting_state, wait
from test_native_workflow import NativeCase
from disposition_storage_support import store
from queuetie.disposition_operations import transition_tasks
from queuetie.operations import change_state, done_task
from queuetie.tracker import Tracker


def retained(ident, disposition, *, parent=None, **fields):
    text = definition(ident, **fields)
    match = re.search(r'<!-- task: (.*?) -->', text)
    metadata = json.loads(match[1])
    metadata['disposition'] = disposition
    if parent is not None:
        metadata['parent'] = parent
    return text[:match.start(1)] + json.dumps(metadata) + text[match.end(1):]


class DispositionProjectionTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='queuetie planned projection ')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def assert_same_delivery(self, mixed, planned, counts=(1, 2, 7, 100)):
        for count in counts:
            with self.subTest(count=count):
                actual = mixed.plan(count)
                self.assertEqual(actual.pop('review_count'), 2)
                self.assertEqual(actual.pop('rejected_count'), 2)
                expected = planned.plan(count)
                if actual['after_forecast'] == 'no-planned-work':
                    self.assertEqual(expected['after_forecast'], 'complete')
                    actual['after_forecast'] = 'complete'
                self.assertEqual(actual, expected)
                self.assertEqual(scheduling_projection(expected),
                                 scheduling_projection(reference_plan(planned, count)))
        self.assertEqual(mixed.ready_units(), planned.ready_units())

    def test_seeded_delivery_diamonds_units_gates_sequences_and_all_wait_clocks(self):
        for seed in range(12):
            rng = random.Random(seed)
            parts = [
                definition('01.01', priority=rng.randrange(8)),
                definition('01.02', requires=['01.01'], priority=rng.randrange(8)),
                definition('01.03', requires=['01.01'], priority=rng.randrange(8)),
                definition('01.04', requires=['01.02', '01.03'], priority=rng.randrange(8)),
                definition('01.05', unit='delivery-pair', requires=['01.04']),
                definition('01.06', unit='delivery-pair', requires=['01.04']),
                definition('G01.1'), definition('G01.2'),
                definition('02.01', requires=['G01']),
                definition('90.01'), definition('90.02', requires=['90.01']),
                definition('G90.1'), sequence('delivery', ['01.01', '01.02', '01.04']),
            ]
            dormant = [
                retained('01.90', 'unplanned', priority=0, requires=['90.01']),
                retained('90.90', 'rejected', priority=0, after=['01.90']),
                retained('02.90', 'unplanned', priority=10**12, after=['02.91']),
                retained('02.91', 'rejected', priority=0, requires=['02.90']),
            ]
            state = waiting_state()
            for ident in ('01.01', '01.03', '01.05', '90.01'):
                choice = rng.randrange(5)
                if choice < 3:
                    state['deferrals'][ident] = wait(('indefinite', 'date', 'commits')[choice],
                                                    rng.choice((5, 16, 25)))
            if seed % 3 == 0:
                state['current'] = dict(task='01.03', reason='Explicit planned focus', at_commit=None)
            mixed_state = deepcopy(state)
            for ident, kind in zip(('01.90', '90.90', '02.90', '02.91'),
                                   ('date', 'commits', 'indefinite', 'date')):
                mixed_state['deferrals'][ident] = wait(kind, 5)
            combined = parts[:]
            for text in dormant:
                combined.insert(rng.randrange(len(combined) + 1), text)
            for optional in (False, True):
                with self.subTest(seed=seed, include_optional=optional):
                    planned = staged(self.root, ''.join(parts), state=deepcopy(state),
                                     optional_groups=['90'], include_optional=optional)
                    mixed = staged(self.root, ''.join(combined), state=deepcopy(mixed_state),
                                   optional_groups=['90'], include_optional=optional)
                    planned.commit_distances = mixed.commit_distances = {'a' * 40: 20}
                    before = deepcopy((mixed.state, mixed.tasks, mixed.edges, mixed.done))
                    self.assert_same_delivery(mixed, planned)
                    self.assertEqual(before, (mixed.state, mixed.tasks, mixed.edges, mixed.done))

    def test_legacy_offplan_current_and_waits_never_override_real_planned_work(self):
        for disposition in ('unplanned', 'rejected'):
            for kind in ('date', 'commits', 'indefinite'):
                state = waiting_state()
                state['current'] = dict(task='01.01', reason='Captured old focus', at_commit=None)
                state['deferrals']['01.01'] = wait(kind, 5)
                tracker = staged(self.root, retained('01.01', disposition, priority=0) +
                                 definition('01.02', priority=999999), state=state)
                tracker.commit_distances = {'a' * 40: 100}
                before = deepcopy(tracker.state)
                with self.subTest(disposition=disposition, kind=kind):
                    self.assertIsNone(tracker.active())
                    self.assertEqual(tracker.next_task()['task'], '01.02')
                    report = tracker.plan(100)
                    self.assertEqual([r['tasks'] for r in report['forecast']], [['01.02']])
                    self.assertEqual(report['deferred'], [])
                    self.assertIsNotNone(tracker.deferral('01.01'))
                    row = tracker.status('01.01')
                    self.assertEqual(row['status'], disposition)
                    self.assertEqual(row['state'], 'pending')
                    self.assertTrue(row['enabled'])
                    for key in ('active', 'deferred', 'prerequisite_ready', 'selectable'):
                        self.assertFalse(row[key], key)
                    self.assertEqual(tracker.state, before)

    def test_optional_policy_never_promotes_offplan_or_miscounts_exclusions(self):
        tracker = staged(self.root, retained('90.01', 'unplanned') +
                         retained('90.02', 'rejected') + definition('90.03'), optional_groups=['90'])
        before = deepcopy(tracker.state)
        self.assertEqual(tracker.plan()['pending_tasks'], 0)
        self.assertEqual(tracker.plan()['total_pending_tasks'], 1)
        self.assertEqual(tracker.plan()['optional_excluded_pending'], 1)
        self.assertEqual(tracker.next_task()['selection_status'], 'no-planned-work')
        tracker.include_optional = True
        self.assertEqual(tracker.next_task()['task'], '90.03')
        report = tracker.plan(100)
        self.assertEqual([r['tasks'] for r in report['forecast']], [['90.03']])
        self.assertEqual(report['pending_tasks'], 1)
        self.assertEqual(report['total_pending_tasks'], 1)
        self.assertEqual(report['optional_excluded_pending'], 0)
        self.assertEqual(tracker.state, before)

    def test_captured_completion_is_lifecycle_evidence_not_offplan_eligibility(self):
        text = (retained('01.01', 'unplanned', done=True) +
                retained('01.02', 'rejected', done=True) + definition('01.03', done=True))
        tracker = staged(self.root, text)
        self.assertEqual(tracker.done, {'01.01', '01.02', '01.03'})
        for ident, disposition in (('01.01', 'unplanned'), ('01.02', 'rejected')):
            row = tracker.status(ident)
            self.assertTrue(row['complete'])
            self.assertEqual(row['state'], 'done')
            self.assertEqual(row['status'], disposition)
            self.assertFalse(row['selectable'])
        report = tracker.plan()
        self.assertEqual(report['forecast'], [])
        self.assertEqual(report['queue_status'], 'no-planned-work')
        self.assertEqual(report['after_forecast'], 'no-planned-work')
        self.assertEqual((report['review_count'], report['rejected_count']), (1, 1))
        self.assertEqual(tracker.next_task()['selection_status'], 'no-planned-work')

    def test_parent_disposition_is_organization_without_child_authorization(self):
        tracker = staged(self.root, retained('01.01', 'unplanned') +
                         retained('01.02', 'planned', parent='01.01') +
                         retained('01.03', 'rejected', parent='01.02'))
        self.assertEqual(tracker.next_task()['task'], '01.02')
        self.assertEqual([r['tasks'] for r in tracker.plan(100)['forecast']], [['01.02']])
        self.assertEqual(tracker.children['01.01'], ['01.02'])
        self.assertEqual(tracker.children['01.02'], ['01.03'])
        self.assertEqual(tracker.status('01.01')['status'], 'unplanned')
        self.assertEqual(tracker.status('01.03')['status'], 'rejected')

    def test_explicit_and_absent_planned_values_keep_exact_all_planned_reports(self):
        plain = staged(self.root, definition('01.01') + definition('G01.1'))
        explicit = staged(self.root, retained('01.01', 'planned') + retained('G01.1', 'planned'))
        self.assertEqual(plain.plan(), explicit.plan())
        self.assertEqual(plain.next_task(), explicit.next_task())
        self.assertEqual(plain.ready_units(), explicit.ready_units())
        self.assertEqual(plain.markdown(), explicit.markdown())
        self.assertNotIn('review_count', plain.plan())
        self.assertNotIn('review_count', plain.next_task())


class DispositionViewTests(NativeCase):
    def work_ids(self, text):
        return re.findall(r'^- \[[ x]\] \*\*([A-Z0-9.]+) — ', text, re.M)

    def test_configured_views_separate_review_from_delivery_without_changing_history(self):
        self.views()
        pair = {'provider': 'unavailable', 'spec': 'exact café\nkeep raw'}
        self.add('01.01', title='Review idea', model_override=pair)
        self.add('01.02', title='Retained rejection')
        self.add('02.01', title='Planned now')
        self.add('02.02', title='Planned wait')
        self.add('90.01', title='Optional commitment')
        self.add('03.01', title='Completed delivery')
        change_state(self.root, 'defer', ident='02.02', reason='Planned hold', indefinite=True)
        done_task(self.root, '03.01', message='Real preserved success.')
        journal = (self.root / 'COMPLETIONS.md').read_bytes()
        transition_tasks(self.root, ['01.01'], 'unplanned', reason='Needs explicit review')
        transition_tasks(self.root, ['01.02'], 'rejected', reason='Not intended for delivery')
        self.checked()
        pending = (self.root / 'TODO.md').read_text()
        self.assertEqual(self.work_ids(pending), ['02.01'])
        self.assertEqual(self.work_ids((self.root / 'DEFERRED.md').read_text()), ['02.02', '90.01'])
        self.assertEqual(self.work_ids((self.root / 'DONE.md').read_text()), ['03.01'])
        review, rejection = pending.split('## Unplanned review', 1)[1].split('## Rejected decisions', 1)
        self.assertIn('01.01', review)
        self.assertNotIn('01.02', review)
        self.assertIn('01.02', rejection)
        self.assertNotIn('01.01', rejection)
        self.assertIn(json.dumps(pair['spec'], ensure_ascii=True), html.unescape(review))
        queue = (self.root / '.queuetie/QUEUE.md').read_text()
        self.assertIn('**Remaining required tasks:** 2.', queue)
        self.assertIn('[unplanned]:', queue)
        self.assertIn('These requests do not authorize implementation.', queue)
        self.assertEqual((self.root / 'COMPLETIONS.md').read_bytes(), journal)
        before = self.files()
        change_state(self.root, 'sync')
        self.assertEqual(self.files(), before)

    def test_old_offplan_wait_and_success_remain_captured_outside_delivery_views(self):
        self.views()
        self.add('01.01', title='Stored old hold')
        self.add('01.02', title='Stored old success')
        change_state(self.root, 'defer', ident='01.01', reason='Captured before withdrawal', indefinite=True)
        done_task(self.root, '01.02', message='Original completed cycle.')
        journal = (self.root / 'COMPLETIONS.md').read_bytes()
        store(self.root, 'unplanned', ident='01.01')
        store(self.root, 'rejected', ident='01.02')
        state = (self.root / 'task-state.json').read_bytes()
        change_state(self.root, 'sync')
        self.checked()
        self.assertEqual((self.root / 'task-state.json').read_bytes(), state)
        self.assertEqual((self.root / 'COMPLETIONS.md').read_bytes(), journal)
        self.assertEqual(self.work_ids((self.root / 'TODO.md').read_text()), [])
        self.assertEqual(self.work_ids((self.root / 'DEFERRED.md').read_text()), [])
        completed = (self.root / 'DONE.md').read_text()
        self.assertEqual(self.work_ids(completed), ['01.02'])
        self.assertIn('Original completed cycle.', completed)
        self.assertIn('Planning disposition: rejected.', completed)
        self.assertIsNotNone(Tracker(self.root).deferral('01.01'))


if __name__ == '__main__':
    unittest.main()
