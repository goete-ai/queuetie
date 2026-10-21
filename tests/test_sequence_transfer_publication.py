"""Real durable boundaries, refusal integrity and corruption checks for 25.02."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
from unittest import mock

from queuetie.completion_state import digest
from queuetie.errors import TaskError
from queuetie.notes import note_task
from queuetie.operations import add_task, change_state, edit_task
from queuetie.sequence_ops import change_sequence
from queuetie.sequence_transfer_operations import transfer_tasks
from queuetie.sequence_transfer_state import intent_digest, state_digest
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker
from queuetie.validation import check_project
from test_product import ProductCase
from sequence_transfer_support import create, move, managed


def interrupt(root, *, step, after=False):
    calls = []
    def writer(path, text):
        calls.append(path)
        if len(calls) == step and not after:
            raise OSError('injected transfer boundary')
        atomic_write(path, text)
        if len(calls) == step and after:
            raise OSError('injected transfer boundary')
    with mock.patch('queuetie.operations.atomic_write', side_effect=writer):
        try:
            transfer_tasks(root, move())
        except OSError as error:
            if 'injected transfer boundary' not in str(error):
                raise
        else:
            raise AssertionError('fault did not reach requested boundary')
    return calls


class SequenceTransferPublicationTests(ProductCase):
    def refusal(self, root, call):
        before = managed(root)
        with self.assertRaises(TaskError) as caught:
            call()
        self.assertEqual(managed(root), before)
        return caught.exception

    def boundary(self, step, after, recovery):
        create(self.root, views=True, crlf=True)
        raw_done = Tracker(self.root).config.done.read_bytes()
        calls = interrupt(self.root, step=step, after=after)
        self.assertEqual(len(calls), step)
        state = json.loads((self.root / 'task-state.json').read_bytes())
        pending = state.get('pending_transfer')
        identity = pending['event']['operation_id'] if pending else (
            (state.get('sequence_transfers') or [{}])[-1].get('operation_id'))
        if pending:
            self.assertEqual(self.refusal(self.root, lambda: Tracker(self.root)).code, 'recovery_pending')
            self.assertEqual(self.refusal(self.root, lambda: transfer_tasks(self.root, move(), dry_run=True)).code, 'recovery_pending')
        if recovery == 'retry':
            tracker, report = transfer_tasks(self.root, move())
            if identity is not None:
                self.assertEqual(report['operation_id'], identity)
        else:
            change_state(self.root, 'sync')
            tracker = Tracker(self.root)
            if step == 1 and not after:
                # No durable authorization exists. Sync must not invent a move.
                self.assertEqual(tracker.sequence_membership['01.02'], 'alpha')
                self.assertFalse(tracker.state.get('sequence_transfers'))
                tracker, _ = transfer_tasks(self.root, move())
        # A settled exact retry never silently repairs unfinished derived outputs.
        change_state(self.root, 'sync')
        tracker = Tracker(self.root)
        self.assertEqual(tracker.sequences['alpha'].items, ('01.01', '01.03'))
        self.assertEqual(tracker.sequences['beta'].items, ('01.02', '02.01'))
        self.assertIsNone(tracker.state['pending_transfer'])
        self.assertEqual(len(tracker.state['sequence_transfers']), 1)
        self.assertEqual(tracker.config.done.read_bytes(), raw_done)
        self.assertEqual(tracker.config.tasks.stat().st_mode & 0o777, 0o640)
        check_project(tracker, generated=True, strict_evidence=True)
        before = managed(self.root)
        _, retry = transfer_tasks(self.root, move())
        self.assertTrue(retry['already_applied'])
        self.assertEqual(before, managed(self.root))

    def test_readers_and_unrelated_mutations_do_not_recover(self):
        create(self.root)
        interrupt(self.root, step=2)
        calls = [lambda: Tracker(self.root),
                 lambda: edit_task(self.root, '09.02', changes={'title': 'Not authorized'}),
                 lambda: note_task(self.root, '09.01', message='Unrelated'),
                 lambda: change_sequence(self.root, 'edit', 'empty', title='Unrelated'),
                 lambda: transfer_tasks(self.root, move(reason='different'))]
        for call in calls:
            self.assertEqual(self.refusal(self.root, call).code, 'recovery_pending')

    def test_final_receipt_retry_does_not_repair_stale_views(self):
        create(self.root, views=True)
        interrupt(self.root, step=4)
        before = managed(self.root)
        _, report = transfer_tasks(self.root, move())
        self.assertTrue(report['already_applied'])
        self.assertEqual(before, managed(self.root))
        with self.assertRaises(TaskError):
            check_project(Tracker(self.root), generated=True)
        change_state(self.root, 'sync')
        check_project(Tracker(self.root), generated=True)

    def test_recovery_refuses_any_changed_bound_input(self):
        for field in ('tasks', 'done', 'todo', 'config', 'policy', 'view'):
            with self.subTest(field=field), tempfile.TemporaryDirectory() as directory:
                root = Path(directory); tracker = create(root, views=True)
                interrupt(root, step=2)
                path = {'tasks': tracker.config.tasks, 'done': tracker.config.done, 'todo': tracker.config.todo,
                        'config': tracker.config.config_file, 'policy': tracker.config.policy,
                        'view': root / 'Full Pending.md'}[field]
                original = path.read_bytes() if path.exists() else None
                if field == 'policy':
                    path.write_text('{"schema":1,"optional_groups":[]}\n')
                else:
                    path.write_bytes((original or b'') + b'\n# Concurrent retained edit\n')
                for call in (lambda: change_state(root, 'sync'), lambda: transfer_tasks(root, move())):
                    self.refusal(root, call)
                if original is None: path.unlink()
                else: path.write_bytes(original)
                change_state(root, 'sync')
                check_project(Tracker(root), generated=True)

    def test_cas_rejects_external_edit_after_intent_publication(self):
        create(self.root)
        fired = False
        def writer(path, text):
            nonlocal fired
            atomic_write(path, text)
            if path.name == 'task-state.json' and not fired:
                fired = True
                target = self.root / 'TASKS.md'
                target.write_bytes(target.read_bytes() + b'\nConcurrent author text\n')
        with mock.patch('queuetie.operations.atomic_write', side_effect=writer):
            with self.assertRaises(TaskError): transfer_tasks(self.root, move())
        self.assertTrue((self.root / 'TASKS.md').read_bytes().endswith(b'Concurrent author text\n'))
        self.assertIsNotNone(json.loads((self.root / 'task-state.json').read_bytes())['pending_transfer'])

    def test_resigned_extra_edit_cannot_authorize_task_changes(self):
        before = create(self.root)
        interrupt(self.root, step=2)
        state_path = before.config.state
        state = json.loads(state_path.read_bytes()); receipt = state['pending_transfer']
        task = before.tasks['09.02']
        receipt['edits'].append(dict(start=task.title_start, before=task.title, after='Forged change'))
        receipt['edits'].sort(key=lambda row: row['start'])
        text = before.catalogue_text
        for row in reversed(receipt['edits']):
            text = text[:row['start']] + row['after'] + text[row['start'] + len(row['before']):]
        receipt['event']['after_tasks'] = digest(text.encode('utf-8'))
        receipt['intent_sha256'] = intent_digest(receipt)
        atomic_write(state_path, json.dumps(state, ensure_ascii=False))
        self.refusal(self.root, lambda: change_state(self.root, 'sync'))
        self.assertEqual(before.config.tasks.read_bytes(), before.catalogue_text.encode('utf-8'))

    def test_forged_final_event_and_epoch_corruption_are_rejected(self):
        create(self.root)
        tracker, _ = transfer_tasks(self.root, move())
        original = deepcopy(tracker.state)
        mutations = [lambda s: s.update(extra=True),
                     lambda s: s['sequence_epochs']['tasks'].update({'01.02': True}),
                     lambda s: s['sequence_transfers'][0].update(completion_evidence=True),
                     lambda s: s['sequence_transfers'][0].update(recorded_at='2026-99-99T00:00:00+00:00'),
                     lambda s: s['sequence_transfers'][0]['request'].update(extra=True),
                     lambda s: s['sequence_transfers'][0]['sequences']['alpha']['after'].append('01.02'),
                     lambda s: s['sequence_transfers'].append(deepcopy(s['sequence_transfers'][0]))]
        for mutate in mutations:
            with self.subTest(mutation=mutate):
                state = deepcopy(original); mutate(state)
                atomic_write(tracker.config.state, json.dumps(state))
                self.refusal(self.root, lambda: change_state(self.root, 'sync'))
        atomic_write(tracker.config.state, json.dumps(original))
        check_project(Tracker(self.root), generated=True)

    def test_pending_hash_state_edit_and_generation_mismatch_are_refused(self):
        tracker = create(self.root)
        interrupt(self.root, step=2)
        original = json.loads(tracker.config.state.read_bytes())
        def hash_change(s): s['pending_transfer']['intent_sha256'] = '0' * 64
        def epoch_change(s): s['sequence_epochs']['tasks']['01.02'] = 10
        def source_change(s):
            s['pending_transfer']['event']['memberships']['01.02']['before']['position'] = 0
            s['pending_transfer']['intent_sha256'] = intent_digest(s['pending_transfer'])
        for mutate in (hash_change, epoch_change, source_change):
            state = deepcopy(original); mutate(state)
            atomic_write(tracker.config.state, json.dumps(state))
            self.refusal(self.root, lambda: change_state(self.root, 'sync'))
        atomic_write(tracker.config.state, json.dumps(original))
        change_state(self.root, 'sync')
        check_project(Tracker(self.root), generated=True)

    def legacy_append_boundary(self, step, after):
        create(self.root)
        original, _ = transfer_tasks(self.root, move())
        paths = []
        def writer(path, text):
            paths.append(path.name)
            if len(paths) == step and not after:
                raise OSError('legacy append interruption before replacement')
            atomic_write(path, text)
            if len(paths) == step and after:
                raise OSError('legacy append interruption after replacement')
        with mock.patch('queuetie.operations.atomic_write', side_effect=writer):
            with self.assertRaises(OSError):
                add_task(self.root, '01.09', title='New appended identity', in_sequence='alpha')
        self.assertEqual(paths[0], 'TASKS.md')
        current = Tracker(self.root)  # No epoch may reference an unpublished identity.
        self.assertEqual(current.state['sequence_transfers'], original.state['sequence_transfers'])
        change_state(self.root, 'sync')
        check_project(Tracker(self.root), generated=True, strict_evidence=True)
        if '01.09' in current.tasks:
            # Moving away and back after an interrupted append is still a new
            # managed generation; do not revive an old transfer receipt.
            change_sequence(self.root, 'edit', 'alpha', items=list(original.sequences['alpha'].items))
            with self.assertRaises(TaskError) as caught:
                transfer_tasks(self.root, move())
            self.assertEqual(caught.exception.details['reason'], 'stale_retry')

    def test_new_writer_lock_is_not_created_by_pending_preview(self):
        create(self.root)
        interrupt(self.root, step=2)
        (self.root / '.task-state.lock').unlink()
        self.refusal(self.root, lambda: transfer_tasks(self.root, move(), dry_run=True))
        self.assertFalse((self.root / '.task-state.lock').exists())


# Five real writes: intent, single TASKS generation, final state, TODO, full view.
# Every before/after point is independently discovered and reported as a test.
for step in range(1, 6):
    for after in (False, True):
        for recovery in ('retry', 'sync'):
            def bind(step=step, after=after, recovery=recovery):
                def test(self): self.boundary(step, after, recovery)
                return test
            setattr(SequenceTransferPublicationTests,
                    f'test_boundary_{step}_{"after" if after else "before"}_{recovery}', bind())

# Legacy append now introduces epoch state without referencing a not-yet-written
# task. Exercise all three authority/view replacements on both sides.
for step in range(1, 4):
    for after in (False, True):
        def bind_legacy(step=step, after=after):
            def test(self): self.legacy_append_boundary(step, after)
            return test
        setattr(SequenceTransferPublicationTests,
                f'test_legacy_append_{step}_{"after" if after else "before"}', bind_legacy())
