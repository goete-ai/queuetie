"""Affected-gate freshness and genuine prior-version intent/retry compatibility."""
from contextlib import contextmanager
from copy import deepcopy
import json
from pathlib import Path
import shutil
from unittest import mock

from queuetie.errors import TaskError
from queuetie.operations import add_task, change_state, edit_task
from queuetie.sequence_transfer_operations import capture_revision, transfer_tasks
from queuetie.sequence_transfers import propose_transfer
from queuetie.storage import state_lock
from queuetie.tracker import Tracker
from queuetie.validation import check_project
from disposition_storage_support import as_schema
from test_product import ProductCase
from sequence_transfer_support import create, move, managed
from sequence_transfer_graph_support import closed_delivery
from sequence_transfer_support import fresh

LEGACY = Path(__file__).parent / 'fixtures/sequence_transfer_graph/legacy-25.02'
ORIGIN = json.loads((LEGACY / 'origin.json').read_text())


class TransferGraphFreshnessTests(ProductCase):
    def setUp(self):
        super().setUp()
        create(self.root)
        add_task(self.root, 'G01.1', title='Numeric gate', description='Original acceptance contract')

    def refuse(self, call, reason):
        before = managed(self.root)
        with self.assertRaises(TaskError) as caught:
            call()
        self.assertEqual(caught.exception.details.get('reason'), reason)
        self.assertEqual(managed(self.root), before)

    def test_gate_acceptance_prose_changes_stale_both_review_entrypoints(self):
        request = move()
        request['expected_revision'] = capture_revision(Tracker(self.root), request)
        edit_task(self.root, 'G01.1', changes={'description': 'Different delivery acceptance'})
        self.refuse(lambda: propose_transfer(Tracker(self.root), request), 'stale_revision')
        self.refuse(lambda: transfer_tasks(self.root, request, dry_run=True), 'stale_revision')
        self.refuse(lambda: transfer_tasks(self.root, request), 'stale_revision')

    def test_gate_title_change_invalidates_new_keyed_receipt_without_legacy_fallback(self):
        transfer_tasks(self.root, move())
        edit_task(self.root, 'G01.1', changes={'title': 'New meaning for the same gate'})
        self.refuse(lambda: transfer_tasks(self.root, move()), 'stale_retry')

    def test_independent_gate_prose_does_not_overinvalidate_review(self):
        add_task(self.root, 'G09.1', title='Unrelated numeric gate')
        request = move()
        request['expected_revision'] = capture_revision(Tracker(self.root), request)
        edit_task(self.root, 'G09.1', changes={'description': 'Independent acceptance prose'})
        tracker, result = transfer_tasks(self.root, request)
        self.assertTrue(result['changed'])
        self.assertEqual(tracker.tasks['G09.1'].description, 'Independent acceptance prose')

    def test_gate_dependency_change_after_preview_invalidates_review(self):
        request = move()
        request['expected_revision'] = capture_revision(Tracker(self.root), request)
        edit_task(self.root, 'G01.1', changes={'requires': ['09.02']})
        self.refuse(lambda: transfer_tasks(self.root, request), 'stale_revision')

    def test_changed_gate_between_capture_and_lock_refuses_without_publication(self):
        after_external_edit = None
        @contextmanager
        def intervene(root):
            nonlocal after_external_edit
            edit_task(root, 'G01.1', changes={'description': 'Concurrent gate acceptance edit'})
            after_external_edit = managed(root)
            with state_lock(root) as held:
                yield held
        with mock.patch('queuetie.sequence_transfer_operations.state_lock', side_effect=intervene):
            with self.assertRaises(TaskError) as caught:
                transfer_tasks(self.root, move())
        self.assertEqual(caught.exception.details['reason'], 'stale_revision')
        self.assertEqual(managed(self.root), after_external_edit)
        self.assertEqual(Tracker(self.root).sequence_membership['01.02'], 'alpha')
        self.assertFalse(Tracker(self.root).state.get('sequence_transfers'))

    def test_new_gate_added_after_preview_expands_affected_binding(self):
        request = move()
        request['expected_revision'] = capture_revision(Tracker(self.root), request)
        add_task(self.root, 'G01.2', title='New final numeric gate')
        self.refuse(lambda: transfer_tasks(self.root, request), 'stale_revision')

    def test_new_downstream_completed_definition_changes_cannot_reuse_old_preview(self):
        # The shared signature binds completion and effective downstream edges,
        # not merely the two edited sequence strings.
        request = move()
        request['expected_revision'] = capture_revision(Tracker(self.root), request)
        add_task(self.root, '03.01', title='New dependant', requires=['G01.1'])
        self.refuse(lambda: transfer_tasks(self.root, request), 'stale_revision')


class TransferLegacyGraphReceiptTests(ProductCase):
    def load(self, phase):
        for source in (LEGACY / phase).iterdir():
            shutil.copy2(source, self.root / source.name)
        return deepcopy(ORIGIN['request'])

    def assert_settled(self):
        tracker = Tracker(self.root)
        self.assertIsNone(tracker.state['pending_transfer'])
        self.assertEqual(tracker.state['sequence_transfers'], [ORIGIN['event']])
        self.assertEqual(tracker.sequences['alpha'].items, ('01.01',))
        self.assertEqual(tracker.sequences['beta'].items, ('01.02', '02.01'))
        for source in (LEGACY / 'settled').iterdir():
            if source.name == 'task-state.json':
                # Prior epoch counters were inserted from a Python set. A
                # recovered state preserves exact values/history, not another
                # process's incidental JSON object-key serialization order.
                # Settling may start scope history (38.02); every recorded
                # value is otherwise preserved exactly.
                recorded = json.loads(source.read_bytes())
                self.assertEqual(as_schema(json.loads((self.root / source.name).read_bytes()), recorded['schema']),
                                 recorded)
            else:
                self.assertEqual((self.root / source.name).read_bytes(), source.read_bytes(), source.name)
        check_project(tracker, generated=True, strict_evidence=True)
        return tracker

    def test_original_25_02_review_token_is_accepted_without_fabricating_history(self):
        request = self.load('before')
        request['expected_revision'] = ORIGIN['revision']
        self.assertTrue(propose_transfer(Tracker(self.root), request)['can_apply'])
        tracker, report = transfer_tasks(self.root, request)
        self.assertTrue(report['changed'])
        self.assertNotEqual(report['event']['revision'], ORIGIN['revision'])
        self.assertNotEqual(report['event']['operation_id'], ORIGIN['event']['operation_id'])
        self.assertEqual(tracker.config.done.read_bytes(), (LEGACY / 'before/DONE.md').read_bytes())

    def test_genuine_25_02_settled_receipt_is_a_write_free_exact_retry(self):
        request = self.load('settled')
        request['expected_revision'] = ORIGIN['revision']
        before = managed(self.root)
        for preview in (False, True):
            _, report = transfer_tasks(self.root, request, dry_run=preview)
            self.assertTrue(report['already_applied'])
            self.assertEqual(report['operation_id'], ORIGIN['event']['operation_id'])
            self.assertEqual(managed(self.root), before)
        self.assert_settled()

    def test_genuine_25_02_intent_before_tasks_recovers_by_sync(self):
        self.load('pending')
        change_state(self.root, 'sync')
        self.assert_settled()

    def test_genuine_25_02_intent_after_tasks_recovers_by_sync(self):
        self.load('pending')
        shutil.copy2(LEGACY / 'settled/TASKS.md', self.root / 'TASKS.md')
        change_state(self.root, 'sync')
        self.assert_settled()

    def test_genuine_25_02_intent_recovers_by_exact_authorized_retry(self):
        request = self.load('pending')
        _, report = transfer_tasks(self.root, request)
        self.assertTrue(report['recovered'])
        self.assertEqual(report['operation_id'], ORIGIN['event']['operation_id'])
        self.assertEqual(report['required_actions'], {k: [] for k in ('acknowledge_gates', 'reopen', 'clear_selection', 'cancel_deferrals')})
        self.assert_settled()

    def test_legacy_retry_still_refuses_changed_affected_definitions(self):
        request = self.load('settled')
        edit_task(self.root, '01.02', changes={'title': 'A different reviewed target'})
        before = managed(self.root)
        with self.assertRaises(TaskError) as caught:
            transfer_tasks(self.root, request)
        self.assertEqual(caught.exception.details['reason'], 'stale_retry')
        self.assertEqual(managed(self.root), before)

    def test_legacy_pending_input_tampering_is_not_masked_by_hash_compatibility(self):
        request = self.load('pending')
        path = self.root / 'TASKS.md'
        path.write_bytes(path.read_bytes().replace(b'Legacy G01.1', b'Tampered G01.1'))
        before = managed(self.root)
        for call in (lambda: transfer_tasks(self.root, request), lambda: change_state(self.root, 'sync')):
            with self.assertRaises(TaskError) as caught:
                call()
            self.assertEqual(caught.exception.code, 'conflict')
            self.assertEqual(managed(self.root), before)

    def test_legacy_reader_cannot_recover_an_intent(self):
        request = self.load('pending')
        before = managed(self.root)
        with self.assertRaises(TaskError) as caught:
            transfer_tasks(self.root, request, dry_run=True)
        self.assertEqual(caught.exception.code, 'recovery_pending')
        self.assertEqual(managed(self.root), before)


class TransferLegacyRetainedClaimTests(ProductCase):
    def test_durable_prior_intent_preserves_unrelated_imported_completion(self):
        fixture = LEGACY.parent / 'legacy-25.02-retained-claim'
        origin = json.loads((fixture / 'origin.json').read_text())
        for source in (fixture / 'pending').iterdir():
            shutil.copy2(source, self.root / source.name)
        tracker, report = transfer_tasks(self.root, origin['request'])
        self.assertTrue(report['recovered'])
        self.assertEqual(report['graph_validation']['contract'], '25.02-recovery')
        self.assertEqual(tracker.state['sequence_transfers'], [origin['event']])
        self.assertTrue(tracker.tasks['99.02'].done)
        self.assertEqual(tracker.config.done.read_bytes(), (fixture / 'settled/DONE.md').read_bytes())
        for source in (fixture / 'settled').iterdir():
            if source.name == 'task-state.json':
                # Prior epoch counters were inserted from a Python set. A
                # recovered state preserves exact values/history, not another
                # process's incidental JSON object-key serialization order.
                # Settling may start scope history (38.02); every recorded
                # value is otherwise preserved exactly.
                recorded = json.loads(source.read_bytes())
                self.assertEqual(as_schema(json.loads((self.root / source.name).read_bytes()), recorded['schema']),
                                 recorded)
            else:
                self.assertEqual((self.root / source.name).read_bytes(), source.read_bytes(), source.name)
        # Its imported checkbox has no managed evidence. Never claim a strict
        # evidence pass for that deliberately retained legacy witness.
        check_project(tracker, generated=True)

    def test_old_unpublished_review_does_not_waive_new_claim_validation(self):
        fixture = LEGACY.parent / 'legacy-25.02-retained-claim'
        origin = json.loads((fixture / 'origin.json').read_text())
        for source in (fixture / 'before').iterdir():
            shutil.copy2(source, self.root / source.name)
        request = dict(origin['request'], expected_revision=origin['revision'])
        before = managed(self.root)
        _, report = transfer_tasks(self.root, request, dry_run=True)
        self.assertEqual(report['graph_validation']['contract'], '25.03')
        self.assertEqual(report['required_actions']['reopen'], ['99.02'])
        self.assertFalse(report['can_apply'])
        self.assertEqual(managed(self.root), before)

    def test_new_review_binds_preexisting_completed_correction_outside_moved_component(self):
        fixture = LEGACY.parent / 'legacy-25.02-retained-claim'
        origin = json.loads((fixture / 'origin.json').read_text())
        for source in (fixture / 'before').iterdir():
            shutil.copy2(source, self.root / source.name)
        request = origin['request']
        request['expected_revision'] = capture_revision(Tracker(self.root), request)
        edit_task(self.root, '99.02', changes={'description': 'Changed affected completion contract'})
        before = managed(self.root)
        with self.assertRaises(TaskError) as caught:
            transfer_tasks(self.root, request, dry_run=True)
        self.assertEqual(caught.exception.details['reason'], 'stale_revision')
        self.assertEqual(managed(self.root), before)
