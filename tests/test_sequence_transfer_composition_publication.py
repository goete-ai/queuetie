"""Compound transfer fault boundaries, retained native associations and refusal."""
from copy import deepcopy
import json
from unittest import mock

from queuetie.completion_state import digest
from queuetie.errors import TaskError
from queuetie.notes import note_task
from queuetie.operations import change_state, edit_task
from queuetie.sequence_transfer_operations import transfer_tasks
from queuetie.sequence_transfer_state import intent_digest
from queuetie.state_storage import decode_state
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker
from queuetie.validation import check_project
from sequence_transfer_composition_support import rich, withdrawal
from sequence_transfer_support import managed, forbid_providers
from test_product import ProductCase


def interrupt(root, request, step, after=False):
    writes = []
    def write(path, text):
        writes.append(path)
        if len(writes) == step and not after:
            raise OSError('compound injected boundary')
        atomic_write(path, text)
        if len(writes) == step and after:
            raise OSError('compound injected boundary')
    with forbid_providers(), mock.patch('queuetie.operations.atomic_write', side_effect=write):
        try:
            transfer_tasks(root, request)
        except OSError as error:
            assert str(error) == 'compound injected boundary'
        else:
            raise AssertionError('requested publication boundary was not exercised')
    return writes


class TransferCompositionPublicationTests(ProductCase):
    def refusal(self, call):
        original = managed(self.root)
        with self.assertRaises(TaskError) as caught: call()
        self.assertEqual(managed(self.root), original)
        return caught.exception

    def boundary(self, step, after, recovery):
        before = rich(self.root)
        request = withdrawal(before)
        original = deepcopy(before.state)
        journal = before.config.done.read_bytes()
        calls = interrupt(self.root, request, step, after)
        self.assertEqual(len(calls), step)
        state = decode_state(before.config.state.read_bytes(), 'task state')
        pending = state.get('pending_transfer')
        event = pending['event'] if pending else (state.get('sequence_transfers') or [None])[-1]
        if pending:
            self.assertEqual(self.refusal(lambda: Tracker(self.root)).code, 'recovery_pending')
            self.assertEqual(self.refusal(lambda: transfer_tasks(self.root, request, dry_run=True)).code, 'recovery_pending')
            self.assertFalse(state.get('planning_events'))
            self.assertEqual(state['lifecycle'], original['lifecycle'])
            self.assertEqual(state['current'], original['current'])
            self.assertEqual(state['deferrals'], original['deferrals'])
        if recovery == 'retry':
            transfer_tasks(self.root, request)
        else:
            change_state(self.root, 'sync')
            if step == 1 and not after:
                # Without a durable intent sync cannot authorize any change.
                tracker = Tracker(self.root)
                self.assertEqual(tracker.tasks['01.01'].disposition, 'planned')
                self.assertEqual(tracker.state['current'], original['current'])
                transfer_tasks(self.root, request)
        change_state(self.root, 'sync')  # explicit repair after settled-but-stale view failures
        tracker = Tracker(self.root)
        self.assertEqual(len(tracker.state['sequence_transfers']), 1)
        self.assertEqual(len(tracker.state['planning_events']), 1)
        self.assertEqual(len(tracker.state['lifecycle']), len(original['lifecycle']) + 1)
        if event is not None:
            self.assertEqual(tracker.state['sequence_transfers'][0], event)
            self.assertEqual(tracker.state['planning_events'][-1], event['composition']['planning_event'])
            self.assertEqual(tracker.state['lifecycle'][-1], event['composition']['correction_event'])
        self.assertIsNone(tracker.state['pending_transfer'])
        self.assertIsNone(tracker.state['pending_planning'])
        self.assertIsNone(tracker.state['current'])
        self.assertEqual(tracker.tasks['01.01'].disposition, 'unplanned')
        self.assertEqual(tracker.tasks['03.01'].disposition, 'unplanned')
        self.assertEqual(tracker.sequences['alpha'].items, ('G01.1',))
        self.assertEqual(tracker.state['completions'], original['completions'])
        self.assertEqual(tracker.state['selections'], original['selections'])
        self.assertEqual(tracker.state['deferral_events'][:-1], original['deferral_events'])
        self.assertEqual(tracker.state['deferrals'], {'09.02': original['deferrals']['09.02']})
        self.assertEqual(tracker.config.done.read_bytes(), journal)
        self.assertEqual(tracker.config.tasks.stat().st_mode & 0o777, 0o640)
        check_project(tracker, generated=True, strict_evidence=True)
        original_files = managed(self.root)
        _, retry = transfer_tasks(self.root, request)
        self.assertTrue(retry['already_applied'])
        self.assertEqual(managed(self.root), original_files)

    def test_pending_refuses_readers_unrelated_writers_and_nonidentical_retries(self):
        before = rich(self.root)
        request = withdrawal(before)
        interrupt(self.root, request, 2)
        for call in (lambda: Tracker(self.root),
                     lambda: edit_task(self.root, '09.02', changes={'title': 'Not authorized to recover'}),
                     lambda: note_task(self.root, '09.02', message='Not a recovery'),
                     lambda: transfer_tasks(self.root, dict(request, reason='Different authority'))):
            self.assertEqual(self.refusal(call).code, 'recovery_pending')
        change_state(self.root, 'sync')
        check_project(Tracker(self.root), generated=True, strict_evidence=True)

    def test_settled_retry_does_not_repair_incomplete_derived_views(self):
        before = rich(self.root)
        request = withdrawal(before)
        interrupt(self.root, request, 4)
        snapshot = managed(self.root)
        _, retry = transfer_tasks(self.root, request)
        self.assertTrue(retry['already_applied'])
        self.assertEqual(managed(self.root), snapshot)
        self.refusal(lambda: check_project(Tracker(self.root), generated=True))
        change_state(self.root, 'sync')
        check_project(Tracker(self.root), generated=True, strict_evidence=True)

    def test_resigned_extra_catalogue_edit_is_not_a_companion_authorization(self):
        before = rich(self.root)
        request = withdrawal(before)
        interrupt(self.root, request, 2)
        state = decode_state(before.config.state.read_bytes(), 'task state')
        receipt = state['pending_transfer']
        task = before.tasks['09.02']
        receipt['edits'].append(dict(start=task.title_start, before=task.title, after='Forged unrelated title'))
        receipt['edits'].sort(key=lambda row: row['start'])
        text = before.catalogue_text
        for row in reversed(receipt['edits']):
            text = text[:row['start']] + row['after'] + text[row['start'] + len(row['before']):]
        event = receipt['event']
        event['after_tasks'] = digest(text.encode('utf-8'))
        event['composition']['planning_event']['source_context']['after_tasks'] = event['after_tasks']
        receipt['intent_sha256'] = intent_digest(receipt)
        atomic_write(before.config.state, json.dumps(state))
        self.refusal(lambda: change_state(self.root, 'sync'))
        self.refusal(lambda: transfer_tasks(self.root, request))
        self.assertEqual(before.config.tasks.read_bytes(), before.catalogue_text.encode('utf-8'))

    def test_changed_done_and_input_generation_refuse_pending_recovery(self):
        before = rich(self.root)
        request = withdrawal(before)
        interrupt(self.root, request, 2, True)
        for path in (before.config.done, before.config.tasks, before.config.config_file, self.root / 'Full Pending.md'):
            with self.subTest(path=path.name):
                original = path.read_bytes()
                path.write_bytes(original + b'\n# An external preserved edit\n')
                self.refusal(lambda: change_state(self.root, 'sync'))
                self.refusal(lambda: transfer_tasks(self.root, request))
                path.write_bytes(original)
        change_state(self.root, 'sync')
        check_project(Tracker(self.root), generated=True, strict_evidence=True)

    def test_native_child_missing_or_modified_is_never_accepted_as_settled(self):
        tracker = rich(self.root)
        tracker, _ = transfer_tasks(self.root, withdrawal(tracker))
        original = deepcopy(tracker.state)
        def missing(s): s['planning_events'].clear()
        def orphan(s): s['sequence_transfers'].clear()
        def rationale(s): s['lifecycle'][-1]['reason'] = 'Forged rationale'
        def unlinked(s): s['planning_events'][-1]['source_context']['composition']['transfer_id'] = '0' * 32
        def cancel(s): s['deferral_events'][-1]['record']['reason'] = 'Forged wait'
        def cycle(s):
            c = s['sequence_transfers'][-1]['composition']
            c['cycle_context']['09.01'] = deepcopy(c['cycle_context']['01.01'])
        for mutate in (missing, orphan, rationale, unlinked, cancel, cycle):
            with self.subTest(mutation=mutate.__name__):
                state = deepcopy(original); mutate(state)
                atomic_write(tracker.config.state, json.dumps(state))
                self.refusal(lambda: Tracker(self.root))
        atomic_write(tracker.config.state, json.dumps(original))
        check_project(Tracker(self.root), generated=True, strict_evidence=True)

    def test_compound_cycle_context_is_bound_to_actual_done_records(self):
        tracker = rich(self.root)
        # No planning child here: transfer-level lifecycle evidence still needs
        # the same journal binding as a native planning decision.
        from sequence_transfer_support import fresh
        from queuetie.sequence_transfers import propose_transfer
        request = dict(fresh(tracker, ['01.01'], 'beta', 1), reason='Reaccept exact changed scope.')
        request['actions'] = propose_transfer(tracker, request)['required_actions']
        tracker, _ = transfer_tasks(self.root, request)
        state = deepcopy(tracker.state)
        compound = state['sequence_transfers'][-1]['composition']
        self.assertIsNone(compound['planning_event'])
        # A structurally well-formed pair is not permission to invent a cycle.
        compound['cycle_context']['01.01']['cycles'] = ['0' * 32]
        compound['postconditions']['01.01']['completion_cycles'] = ['0' * 32]
        atomic_write(tracker.config.state, json.dumps(state))
        self.refusal(lambda: check_project(Tracker(self.root), generated=True))

    def test_pending_native_identity_collision_and_schema_downgrade_are_rejected(self):
        tracker = rich(self.root)
        request = withdrawal(tracker)
        interrupt(self.root, request, 2)
        original = decode_state(tracker.config.state.read_bytes(), 'task state')
        state = deepcopy(original)
        event = state['pending_transfer']['event']
        event['composition']['planning_event']['operation_id'] = event['operation_id']
        state['pending_transfer']['intent_sha256'] = intent_digest(state['pending_transfer'])
        atomic_write(tracker.config.state, json.dumps(state))
        self.refusal(lambda: change_state(self.root, 'sync'))
        atomic_write(tracker.config.state, json.dumps(original))
        change_state(self.root, 'sync')
        state = deepcopy(Tracker(self.root).state)
        state['schema'] = 8
        for key in ('sequence_transfers', 'pending_transfer', 'sequence_epochs'):
            state.pop(key)
        atomic_write(tracker.config.state, json.dumps(state))
        self.refusal(lambda: Tracker(self.root))


# Six measured replacements with both configured generated views changing:
# pending state, one TASKS generation, settled state, TODO, pending/completed views.
for _step in range(1, 7):
    for _after in (False, True):
        for _recovery in ('sync', 'retry'):
            def bind(step, after, recovery):
                def test(self): self.boundary(step, after, recovery)
                return test
            setattr(TransferCompositionPublicationTests,
                    f'test_boundary_{_step}_{"after" if _after else "before"}_{_recovery}',
                    bind(_step, _after, _recovery))
