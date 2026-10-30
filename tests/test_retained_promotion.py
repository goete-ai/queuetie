"""Retained promote-and-place receipts from the b5fce74 writer stay readable (01.18, 01.19).

That unreleased build first published delivery reorganizations with a planned
companion (Plymux events 65ef85b5... and 6d07be7f...). The fixtures are its
actual output; the current writer authors the same shape (01.19).
"""
from copy import deepcopy
import json
from pathlib import Path
import shutil

from queuetie.errors import TaskError
from queuetie.milestone_ops import change_milestone
from queuetie.milestone_reorganization import reorganize_milestones
from queuetie.operations import add_task, change_state, initialize
from queuetie.state_storage import decode_state
from queuetie.tracker import Tracker
from queuetie.validation import check_project
from disposition_storage_support import managed
from test_product import ProductCase

FIXTURES = Path(__file__).resolve().parent / 'fixtures/retained_promotion'
IDENTITY = ('operation_id', 'recorded_at', 'head', 'request_id', 'before_tasks', 'after_tasks', 'revision',
            'post_revision')


class RetainedPromotionTests(ProductCase):
    def retained(self, name='settled'):
        shutil.copytree(FIXTURES / name, self.root, dirs_exist_ok=True)
        raw = json.loads((self.root / 'request.json').read_text())
        (self.root / 'request.json').unlink()
        state = decode_state((self.root / 'task-state.json').read_bytes(), 'task-state.json')
        return raw, (state['pending_transfer']['event'] if name == 'pending' else state['sequence_transfers'][0])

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

    def test_retained_receipt_round_trips_through_native_reads(self):
        raw, event = self.retained()
        tracker = Tracker(self.root)
        self.assertEqual(tracker.state['sequence_transfers'], [event])
        self.assertEqual(event['request']['planning']['disposition'], 'planned')
        self.assertIn('delivery', event['request'])
        self.assertEqual(tracker.tasks['02.01'].disposition, 'planned')
        self.assertEqual(tracker.milestone_membership['02.01'], ['current'])
        self.assertEqual(tracker.state['planning_events'][-1], event['composition']['planning_event'])
        check_project(tracker, generated=True, strict_evidence=True)
        self.assertTrue(json.loads(self.cli('status', '--json').stdout)['ok'])
        self.cli('check', '--generated', '--strict-evidence')
        decision = json.loads(self.cli('status', '02.01', '--json').stdout)['data']['planning_decision']
        self.assertEqual(decision['operation_id'], event['composition']['planning_event']['operation_id'])
        # The current writer recognizes the older receipt as the same request.
        saved = managed(self.root)
        _, retry = reorganize_milestones(self.root, raw)
        self.assertTrue(retry['already_applied'])
        self.assertEqual(retry['event'], event)
        self.assertEqual(saved, managed(self.root))

    def test_current_writer_authors_the_retained_shape(self):
        raw, retained = self.retained()
        fresh = self.root / 'fresh'
        initialize(fresh)
        for ident in ('01.01', '01.02', 'G42.1'):
            add_task(fresh, ident, title=ident)
        change_milestone(fresh, 'add', 'current', title='Current', items=['01.01', '01.02'], gate='G42.1',
                         convert_gate=True, ownership='required')
        add_task(fresh, '02.01', title='Idea', disposition='unplanned', reason='Not yet scheduled.')
        add_task(fresh, '02.02', title='Other idea', disposition='unplanned', reason='Unrelated decision.')
        _, report = reorganize_milestones(fresh, raw)
        event = report['event']
        self.assertEqual(event['request'], retained['request'])
        self.assertEqual(set(event), set(retained))
        strip = lambda e: {k: v for k, v in e.items() if k not in IDENTITY + ('composition',)}
        self.assertEqual(strip(event), strip(retained))
        self.assertEqual(set(event['composition']), set(retained['composition']))
        self.assertEqual(event['composition']['delivery'], retained['composition']['delivery'])

    def test_neighbouring_history_is_unchanged(self):
        _, event = self.retained()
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
        self.retained()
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
        def reconsideration(event):
            event['request']['planning']['disposition'] = 'rejected'
        for change in (unknown, disposition, evidence, reason, reconsideration):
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

    def test_interrupted_retained_publication_recovers_once(self):
        raw, pending = self.retained('pending')
        self.assertEqual(pending['request']['planning']['disposition'], 'planned')
        self.assertIn('interrupted', self.cli('status', expected=2).stderr)
        change_state(self.root, 'sync')  # the current core recovers the older receipt
        after = Tracker(self.root)
        recovered, = after.state['sequence_transfers']
        self.assertEqual(recovered, pending)
        self.assertIsNone(after.state['pending_transfer'])
        self.assertEqual(after.tasks['02.01'].disposition, 'planned')
        self.assertEqual(after.milestone_membership['02.01'], ['current'])
        check_project(after, generated=True, strict_evidence=True)
        saved = managed(self.root)
        change_state(self.root, 'sync')
        _, retry = reorganize_milestones(self.root, raw)
        self.assertTrue(retry['already_applied'])
        self.assertEqual(saved, managed(self.root))


if __name__ == '__main__':
    import unittest
    unittest.main()
