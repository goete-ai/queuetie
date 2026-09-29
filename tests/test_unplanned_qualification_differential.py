"""26.05 paired planned/mixed trackers: delivery behavior is unchanged by intake.

The all-planned control is captured before adding any unplanned record. Each
assertion compares real scheduling structures/CLI results, not hand-authored
expected forecasts, while separately asserting that review is retained.
"""
from copy import deepcopy
from datetime import date
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest import mock

from disposition_storage_support import forbid_providers, managed, PAIR
from queuetie.commitments import disposition_tasks
from queuetie.errors import TaskError
from queuetie.notes import note_task
from queuetie.operations import initialize, add_task, change_state, done_task, edit_task
from queuetie.sequence_ops import change_sequence
from queuetie.tracker import Tracker
from queuetie.validation import check_project
from unplanned_commitment_support import invoke


class UnplannedQualificationDifferentialTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='qt 26.05 differential ')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.control, self.mixed = self.root / 'planned', self.root / 'mixed'
        self.control.mkdir()
        clock = mock.patch('queuetie.clock.today_utc', return_value=date(2028, 2, 28))
        clock.start(); self.addCleanup(clock.stop)
        initialize(self.control, optional_groups=['90'])
        for ident in ('01.01', '01.02', 'G01.1', '02.01', '02.02', 'G02.1', '90.01'):
            add_task(self.control, ident, title='Existing ' + ident,
                     requires=['01.01'] if ident == '01.02' else [],
                     unit='pair' if ident in ('02.01', '02.02') else None)
        change_sequence(self.control, 'add', 'primary', title='Primary', items=['01.01', '01.02', 'G01.1'])
        shutil.copytree(self.control, self.mixed)
        with forbid_providers():
            for ident in ('01.03', '02.03', '09.01', '90.02'):
                add_task(self.mixed, ident, title='Unplanned ' + ident, disposition='unplanned',
                         priority=0, labels=['review'], model_override=deepcopy(PAIR),
                         parent='01.01' if ident == '01.03' else None,
                         requires=['01.03'] if ident == '09.01' else [])

    def compare(self, *, review=4):
        before = managed(self.control), managed(self.mixed)
        with forbid_providers():
            for optional in (False, True):
                with self.subTest(include_optional=optional):
                    left = Tracker(self.control, include_optional=optional)
                    right = Tracker(self.mixed, include_optional=optional)
                    for count in (1, 3, 100):
                        self.assertEqual(left.plan(count)['forecast'], right.plan(count)['forecast'])
                    self.assertEqual(left.pending_units(), right.pending_units())
                    self.assertEqual(left.ready_units(), right.ready_units())
                    self.assertEqual(left.active(), right.active())
                    for ident in left.tasks:
                        self.assertEqual(left.delivery_membership(ident), right.delivery_membership(ident))
                        self.assertEqual(left.edges[ident], right.edges[ident])
                    flags = ['--include-optional'] if optional else []
                    # Exact stdout/stderr/exit for strict-next, not a success-only assertion.
                    self.assertEqual(invoke(self.control, 'next', '--id', *flags, human=True),
                                     invoke(self.mixed, 'next', '--id', *flags, human=True))
                    self.assertEqual(right.review()['review_count'], review)
                    for row in right.review()['items']:
                        self.assertEqual(row['delivery_membership'], dict(group_gates=[], sequence=None))
                        self.assertFalse(row['selectable'])
                    for tracker in (left, right):
                        self.assertEqual(check_project(tracker, strict_evidence=True)['warnings'], [])
        # Generated documents retain their publication clock/optional scope;
        # read-only alternate projections must not silently rewrite them.
        with mock.patch('queuetie.clock.today_utc', return_value=date(2028, 2, 28)):
            for root in (self.control, self.mixed):
                self.assertEqual(check_project(Tracker(root), generated=True, strict_evidence=True)['warnings'], [])
        self.assertEqual(before, (managed(self.control), managed(self.mixed)))

    def both(self, operation, *args, **kwargs):
        for root in (self.control, self.mixed):
            operation(root, *args, **kwargs)

    def test_default_planned_sequences_units_optional_scope_and_graph_are_identical(self):
        self.assertTrue(all('disposition' not in t.metadata for t in Tracker(self.control).tasks.values()))
        self.compare()

    def test_active_selection_and_priority_do_not_promote_review_or_change_forecast(self):
        self.both(change_state, 'select', ident='01.01', reason='Same actual selection')
        edit_task(self.mixed, '01.03', changes={'priority': 0, 'labels': ['urgent-review'],
                                             'description': 'Still not a delivery commitment.'})
        note_task(self.mixed, '09.01', message='A dependency reference and urgency do not plan an idea.')
        self.compare()

    def test_indefinite_wait_fallback_keeps_planned_semantics_and_excludes_intake(self):
        self.both(change_state, 'defer', ident='01.01', indefinite=True, reason='Explicit wait')
        self.both(change_state, 'defer', ident='02.01', indefinite=True, reason='Wait for parallel unit')
        self.compare()
        self.assertEqual(Tracker(self.mixed).tasks['01.01'].disposition, 'planned')
        self.both(change_state, 'undefer', ident='01.01')
        self.compare()

    def test_before_at_and_after_utc_expiry_preserve_native_waits_and_review(self):
        self.both(change_state, 'defer', ident='01.01', until='2028-02-29', reason='Date wait')
        states = [deepcopy(Tracker(root).state) for root in (self.control, self.mixed)]
        for day in ('2028-02-28', '2028-02-29', '2028-03-01'):
            with self.subTest(day=day), mock.patch('queuetie.clock.today_utc', return_value=date.fromisoformat(day)):
                self.compare()
                self.assertEqual([Tracker(root).state for root in (self.control, self.mixed)], states)
                self.assertEqual(Tracker(self.mixed).review()['review_count'], 4)

    def test_real_completion_and_closed_gate_exclude_review_from_acceptance(self):
        for ident in ('01.01', '01.02', 'G01.1'):
            self.both(done_task, ident, message='Actual planned acceptance for ' + ident)
            self.compare()
        mixed = Tracker(self.mixed)
        self.assertTrue(mixed.tasks['G01.1'].done)
        self.assertFalse(mixed.tasks['01.03'].done)
        self.assertEqual(set(mixed.state['completions']), {'01.01', '01.02', 'G01.1'})
        self.assertEqual(mixed.status('01.03')['delivery_membership']['group_gates'], [])

    def test_dependency_edit_cannot_promote_an_unplanned_prerequisite(self):
        before = managed(self.mixed)
        for field in ('requires', 'after'):
            with self.subTest(field=field), forbid_providers(), self.assertRaises(TaskError):
                edit_task(self.mixed, '01.01', changes={field: ['01.03']})
            self.assertEqual(managed(self.mixed), before)
        self.compare()

    def test_historical_tracker_snapshot_never_takes_on_later_commitment(self):
        old = Tracker(self.mixed)
        old_review, old_plan, old_state = old.review(), old.plan(), deepcopy(old.state)
        disposition_tasks(self.mixed, ['01.03'], 'planned', group_only=True,
                          actions={'acknowledge_gates': ['G01.1']}, reason='Explicit fresh commitment')
        new = Tracker(self.mixed)
        self.assertEqual(new.tasks['01.03'].disposition, 'planned')
        self.assertEqual(new.review()['review_count'], 3)
        self.assertEqual(old.review(), old_review)
        self.assertEqual(old.plan(), old_plan)
        self.assertEqual(old.state, old_state)
        self.assertEqual(old.tasks['01.03'].disposition, 'unplanned')
        self.assertEqual(new.state['completions'], old_state['completions'])
        self.assertEqual(check_project(new, generated=True, strict_evidence=True)['warnings'], [])

    def test_stale_destination_snapshot_refuses_without_promoting_or_overwriting(self):
        words = ['disposition', '01.03', '--to', 'planned', '--in-sequence', 'primary',
                 '--before-item', '01.01', '--acknowledge-gate', 'G01.1', '--reason', 'Reviewed placement']
        code, out, err = invoke(self.mixed, *words, '--dry-run')
        self.assertEqual((code, err), (0, ''), out + err)
        revision = json.loads(out)['data']['revision']
        add_task(self.mixed, '03.01', title='New planned anchor')
        change_sequence(self.mixed, 'edit', 'primary', items=['03.01', '01.01', '01.02', 'G01.1'])
        before = managed(self.mixed)
        code, out, err = invoke(self.mixed, *words, '--expected-revision', revision)
        self.assertEqual((code, out), (2, ''), err)
        self.assertEqual(json.loads(err)['error']['details']['reason'], 'stale_revision')
        self.assertEqual(managed(self.mixed), before)
        self.assertEqual(Tracker(self.mixed).tasks['01.03'].disposition, 'unplanned')
