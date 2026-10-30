"""Retained promote-and-place receipts from the unreleased b5fce74 writer stay readable (01.18).

That build published delivery reorganizations with a planned companion (Plymux
events 65ef85b5... and 6d07be7f...). Current authoring still refuses the shape;
retained settled and pending receipts validate and recover exactly.
"""
from contextlib import contextmanager
from copy import deepcopy
import functools
import json
from unittest import mock

from queuetie import sequence_transfer_operations as operations
from queuetie.errors import TaskError
from queuetie.milestone_ops import change_milestone
from queuetie.milestone_reorganization import reorganize_milestones
from queuetie.operations import add_task, change_state, initialize
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker
from queuetie.validation import check_project
from disposition_storage_support import managed
from test_product import ProductCase

REFUSAL = 'delivery reorganization admits explicit withdrawal, not fresh planning'


@contextmanager
def historical_writer():
    """Author as b5fce74 did: a planned companion may join a delivery reorganization."""
    with mock.patch.object(operations, 'canonical_request', functools.partial(operations.canonical_request, retained=True)), \
            mock.patch.object(operations, '_propose', functools.partial(operations._propose, _retained=True)):
        yield


class RetainedPromotionTests(ProductCase):
    def world(self):
        initialize(self.root)
        for ident in ('01.01', '01.02', 'G42.1'):
            add_task(self.root, ident, title=ident)
        change_milestone(self.root, 'add', 'current', title='Current', items=['01.01', '01.02'], gate='G42.1',
                         convert_gate=True, ownership='required')
        add_task(self.root, '02.01', title='Idea', disposition='unplanned', reason='Not yet scheduled.')
        add_task(self.root, '02.02', title='Other idea', disposition='unplanned', reason='Unrelated decision.')

    def promotion(self):
        # The minimized Plymux shape: one group-only target, no sequence, an existing milestone.
        return dict(targets=['02.01'], source={'02.01': None}, destination=None, position=None,
                    reason='Schedule the reviewed idea in the current release.', request_id='planning:idea-promotion',
                    planning=dict(targets=['02.01'], disposition='planned', reason='The user approved this scope.'),
                    delivery=dict(milestones={'current': dict(items=['01.01', '01.02', '02.01'])}))

    def withdrawal(self):
        return dict(targets=['01.02'], source={'01.02': None}, destination=None, position=None,
                    reason='Withdraw the second commitment.', request_id='planning:withdraw-second',
                    planning=dict(targets=['01.02'], disposition='unplanned', reason='Deferred by the user.'),
                    delivery=dict(milestones={'current': dict(items=['01.01', '02.01'])},
                                  obligations=[dict(gate='G42.1', prerequisite='01.02', withdrawal=dict(
                                      reason='Deferred by the user.', commitment=True))]))

    def approved(self, raw):
        raw = deepcopy(raw)
        _, preview = reorganize_milestones(self.root, raw, dry_run=True)
        raw['actions'] = preview['required_actions']
        return raw

    def historical(self):
        self.world()
        with historical_writer():
            raw = self.approved(self.promotion())
            _, report = reorganize_milestones(self.root, raw)
        return raw, report['event']

    def test_new_requests_still_refuse_fresh_planning(self):
        self.world()
        frozen = managed(self.root)
        for dry_run in (True, False):
            with self.subTest(dry_run=dry_run), self.assertRaisesRegex(TaskError, REFUSAL):
                reorganize_milestones(self.root, self.promotion(), dry_run=dry_run)
        self.assertEqual(frozen, managed(self.root))

    def test_retained_receipt_round_trips_through_native_reads(self):
        raw, event = self.historical()
        tracker = Tracker(self.root)
        retained, = tracker.state['sequence_transfers']
        self.assertEqual(retained, event)
        self.assertEqual(retained['request']['planning']['disposition'], 'planned')
        self.assertIn('delivery', retained['request'])
        self.assertEqual(tracker.tasks['02.01'].disposition, 'planned')
        self.assertEqual(tracker.milestone_membership['02.01'], ['current'])
        self.assertEqual(tracker.state['planning_events'][-1], event['composition']['planning_event'])
        check_project(tracker, generated=True, strict_evidence=True)
        status = json.loads(self.cli('status', '--json').stdout)
        self.assertTrue(status['ok'])
        self.cli('check', '--generated', '--strict-evidence')
        decision = json.loads(self.cli('status', '02.01', '--json').stdout)['data']['planning_decision']
        self.assertEqual(decision['operation_id'], event['composition']['planning_event']['operation_id'])
        # An exact retry is still a new authoring request, so it is refused, not replayed.
        saved = managed(self.root)
        with self.assertRaisesRegex(TaskError, REFUSAL):
            reorganize_milestones(self.root, raw)
        self.assertEqual(saved, managed(self.root))

    def test_neighbouring_history_is_unchanged(self):
        _, event = self.historical()
        before = managed(self.root)
        self.cli('status', '--json'); self.cli('check', '--generated')
        self.assertEqual(before, managed(self.root))  # reads rewrite nothing
        # A later supported withdrawal publishes after the retained receipt and leaves it intact.
        after, report = reorganize_milestones(self.root, self.approved(self.withdrawal()))
        self.assertEqual(after.state['sequence_transfers'], [event, report['event']])
        self.assertEqual(after.tasks['01.02'].disposition, 'unplanned')
        self.assertEqual(after.tasks['02.02'].disposition, 'unplanned')
        check_project(Tracker(self.root), generated=True, strict_evidence=True)

    def malformed(self, change):
        self.historical()
        path = self.root / 'task-state.json'
        state = json.loads(path.read_text())
        change(state['sequence_transfers'][0])
        path.write_text(json.dumps(state, indent=2) + '\n')
        with self.assertRaises(TaskError) as caught:
            Tracker(self.root)
        return caught.exception

    def test_malformed_retained_receipts_are_refused(self):
        def unknown(event):
            event['request']['planning']['targets'] = ['09.99']
        def disposition(event):
            event['request']['planning']['disposition'] = 'deferred'
        def evidence(event):
            del event['composition']
        def reason(event):
            event['request']['planning']['reason'] = 'Altered after publication.'
        for change in (unknown, disposition, evidence, reason):
            with self.subTest(change=change.__name__):
                self.setUp()
                self.assertEqual(self.malformed(change).code, 'invalid_data')

    def test_rejected_retained_request_names_its_operation_not_its_content(self):
        secret = 'Private planning rationale.'
        def change(event):
            event['request']['planning']['reason'] = secret
            event['request']['planning']['targets'] = ['09.99']
        error = self.malformed(change)
        event = json.loads((self.root / 'task-state.json').read_text())['sequence_transfers'][0]
        self.assertEqual(error.code, 'invalid_data')
        self.assertEqual(error.details, dict(operation_id=event['operation_id'], request_id='planning:idea-promotion',
                                             position=0, cause='invalid_data', reason=None))
        self.assertIn(event['operation_id'], str(error))
        self.assertNotIn(secret, str(error) + json.dumps(error.details))
        result = self.cli('status', '--json', expected=2)
        self.assertEqual(json.loads(result.stderr)['error']['details']['operation_id'], event['operation_id'])

    def test_interrupted_historical_publication_recovers_once(self):
        self.world()
        with historical_writer():
            raw = self.approved(self.promotion())
            count = 0
            def write(path, text):
                nonlocal count
                count += 1
                if count == 2:
                    raise OSError('publication interrupted after the receipt')
                atomic_write(path, text)
            with mock.patch('queuetie.operations.atomic_write', side_effect=write), self.assertRaises(OSError):
                reorganize_milestones(self.root, raw)
        pending = json.loads((self.root / 'task-state.json').read_text())['pending_transfer']
        self.assertEqual(pending['event']['request']['planning']['disposition'], 'planned')
        self.assertIn('interrupted', self.cli('status', expected=2).stderr)
        change_state(self.root, 'sync')  # the current core, not the historical writer
        after = Tracker(self.root)
        recovered, = after.state['sequence_transfers']
        self.assertEqual((recovered['operation_id'], recovered['request'], recovered['revision']),
                         (pending['event']['operation_id'], pending['event']['request'], pending['event']['revision']))
        self.assertIsNone(after.state['pending_transfer'])
        self.assertEqual(after.tasks['02.01'].disposition, 'planned')
        self.assertEqual(after.milestone_membership['02.01'], ['current'])
        check_project(after, generated=True, strict_evidence=True)
        saved = managed(self.root)
        change_state(self.root, 'sync')
        self.assertEqual(saved, managed(self.root))


if __name__ == '__main__':
    import unittest
    unittest.main()
