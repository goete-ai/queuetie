"""27.04: interrupted archive publication and concurrent actions keep a rejection."""
import json
from pathlib import Path
import tempfile
from unittest import mock

from queuetie.commitments import disposition_tasks
from queuetie.errors import TaskError
from queuetie.lifecycle import restore_task
from queuetie.operations import edit_task, change_state
from queuetie.removal import remove_tasks
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker
from test_rejected_lifecycle import rejected
from unplanned_lifecycle_support import UnplannedLifecycleCase, retained, managed, forbid_providers, ALIAS


class RejectedLifecycleRecoveryTests(UnplannedLifecycleCase):
    def interrupt(self, root, action, *, step, after):
        count = 0
        def write(path, text):
            nonlocal count
            count += 1
            if count == step and not after:
                raise OSError('injected rejected lifecycle interruption')
            atomic_write(path, text)
            if count == step and after:
                raise OSError('injected rejected lifecycle interruption')
        with mock.patch('queuetie.operations.atomic_write', side_effect=write):
            with self.assertRaisesRegex(OSError, 'injected rejected lifecycle'):
                action()
        self.assertEqual(count, step)

    def test_every_remove_restore_boundary_recovers_the_same_rejection(self):
        for operation in ('remove', 'restore'):
            for recovery in ('sync', 'retry'):
                for step in range(1, 5):
                    for after in (False, True):
                        with self.subTest(operation=operation, recovery=recovery, step=step, after=after), \
                                tempfile.TemporaryDirectory() as d, forbid_providers():
                            root = Path(d)
                            initial = rejected(root, custom=True, crlf=True)
                            if operation == 'restore':
                                remove_tasks(root, [ALIAS])
                            action = ((lambda: remove_tasks(root, [ALIAS])) if operation == 'remove' else
                                      (lambda: restore_task(root, ALIAS, reason='Restore declined scope')))
                            self.interrupt(root, action, step=step, after=after)
                            if recovery == 'retry' or step == 1 and not after:
                                action()
                            else:
                                change_state(root, 'sync')
                            tracker = self.strict(root)
                            self.assertEqual(tracker.status(ALIAS)['disposition'], 'rejected')
                            self.assertEqual(retained(tracker), retained(initial))
                            self.assertEqual(sum(e['operation'] == operation for e in tracker.state['lifecycle']), 1)
                            if operation == 'remove':
                                restore_task(root, ALIAS)
                            tracker = self.strict(root)
                            self.assertEqual(tracker.catalogue_text, initial.catalogue_text)
                            self.assertEqual(tracker.config.tasks.stat().st_mode & 0o777, 0o640)
                            self.assertEqual(tracker.config.done.stat().st_mode & 0o777, 0o600)

    def test_changed_rejection_reason_during_interrupted_removal_is_refused(self):
        initial = rejected(self.root, completed_history=False)
        self.interrupt(self.root, lambda: remove_tasks(self.root, [ALIAS]), step=2, after=True)
        path = initial.config.state
        original = path.read_bytes()
        state = json.loads(original)
        event = state['planning_events'][0]
        event['reason'] = event['source_context']['request']['reason'] = 'Concurrent historical rewrite'
        atomic_write(path, json.dumps(state))
        before = managed(self.root)
        with self.assertRaises(TaskError) as caught:
            change_state(self.root, 'sync')
        self.assertEqual(caught.exception.code, 'conflict')
        self.assertEqual(managed(self.root), before)
        path.write_bytes(original)
        change_state(self.root, 'sync')
        self.assertEqual(retained(self.strict()), retained(initial))

    def test_conflicting_concurrent_reconsideration_during_pending_removal_publishes_nothing(self):
        initial = rejected(self.root)
        self.interrupt(self.root, lambda: remove_tasks(self.root, [ALIAS]), step=2, after=False)
        for action in (lambda: disposition_tasks(self.root, [ALIAS], 'unplanned', reason='Concurrent reconsideration'),
                       lambda: disposition_tasks(self.root, [ALIAS], 'rejected', reason='Concurrent amendment',
                                                 amend_reason=True),
                       lambda: edit_task(self.root, ALIAS, changes={'title': 'Concurrent edit'}),
                       lambda: restore_task(self.root, ALIAS)):
            before = managed(self.root)
            with self.assertRaises(TaskError):
                action()
            self.assertEqual(managed(self.root), before)
        remove_tasks(self.root, [ALIAS])
        tracker = self.strict()
        self.assertEqual(tracker.status(ALIAS)['disposition'], 'rejected')
        self.assertEqual(retained(tracker), retained(initial))
