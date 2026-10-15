"""Current composition writer reads genuine prior graph-writer generations."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import shutil

from queuetie.errors import TaskError
from queuetie.operations import change_state, edit_task
from queuetie.sequence_transfer_operations import transfer_tasks
from queuetie.tracker import Tracker
from queuetie.validation import check_project
from sequence_transfer_support import managed, forbid_providers
from test_product import ProductCase

LEGACY = Path(__file__).parent / 'fixtures/sequence_transfer_composition/legacy-25.03'
ORIGIN = json.loads((LEGACY / 'origin.json').read_text())


class TransferCompositionCompatibilityTests(ProductCase):
    def load(self, name):
        for relative, recorded in ORIGIN['snapshots'][name].items():
            path = LEGACY / name / relative
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), recorded['sha256'])
            target = self.root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target)
            # Git/source archives preserve the executable bit, not the original
            # 0640 data-file permissions. Restore the recorded snapshot on the
            # disposable fixture, without changing its pinned source bytes.
            target.chmod(recorded['mode'])
            self.assertEqual(target.stat().st_mode & 0o777, recorded['mode'])
            self.assertEqual(hashlib.sha256(target.read_bytes()).hexdigest(),
                             recorded['sha256'])
        return deepcopy(ORIGIN['request'])

    def test_25_03_settled_receipt_remains_an_exact_write_free_retry(self):
        request = self.load('settled')
        before = managed(self.root)
        original = deepcopy(Tracker(self.root).state)
        with forbid_providers():
            tracker, report = transfer_tasks(self.root, request)
        self.assertTrue(report['already_applied'])
        self.assertEqual(tracker.state, original)
        self.assertEqual(managed(self.root), before)
        self.assertNotIn('composition', tracker.state['sequence_transfers'][-1])
        check_project(tracker, generated=True, strict_evidence=True)

    def recover(self, name, operation):
        request = self.load(name)
        before = json.loads((self.root / 'task-state.json').read_text())
        event = deepcopy(before['pending_transfer']['event'])
        with forbid_providers():
            if operation == 'sync': change_state(self.root, 'sync')
            else: transfer_tasks(self.root, request)
        tracker = Tracker(self.root)
        self.assertEqual(tracker.state['sequence_transfers'], [event])
        self.assertIsNone(tracker.state['pending_transfer'])
        self.assertEqual(tracker.sequences['beta'].items, ('01.02', '02.01'))
        self.assertEqual(tracker.state['planning_events'], [])
        check_project(tracker, generated=True, strict_evidence=True)

    def test_25_03_pending_before_tasks_recovers_by_sync(self):
        self.recover('pending-before-tasks', 'sync')

    def test_25_03_pending_after_tasks_recovers_by_sync(self):
        self.recover('pending-after-tasks', 'sync')

    def test_25_03_pending_after_tasks_recovers_by_exact_retry(self):
        self.recover('pending-after-tasks', 'retry')

    def test_25_03_unpublished_review_token_is_still_valid_for_ordinary_move(self):
        request = self.load('before')
        request['expected_revision'] = ORIGIN['revision']
        tracker, report = transfer_tasks(self.root, request)
        self.assertTrue(report['changed'])
        self.assertEqual(tracker.sequences['beta'].items, ('01.02', '02.01'))
        check_project(tracker, generated=True, strict_evidence=True)

    def test_25_03_receipt_never_hides_affected_later_edits(self):
        request = self.load('settled')
        edit_task(self.root, '01.02', changes={'description': 'A later definition.'})
        before = managed(self.root)
        with self.assertRaises(TaskError) as caught:
            transfer_tasks(self.root, request)
        self.assertEqual(caught.exception.details['reason'], 'stale_retry')
        self.assertEqual(managed(self.root), before)
