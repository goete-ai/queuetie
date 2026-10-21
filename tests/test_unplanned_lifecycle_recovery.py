"""26.04 interrupted lifecycle publication binds accepted unplanned provenance."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
from unittest import mock

from disposition_storage_support import as_schema
from queuetie.completion_state import digest
from queuetie.config import Config
from queuetie.errors import TaskError
from queuetie.lifecycle import restore_task
from queuetie.notes import note_task
from queuetie.operations import initialize, add_task, edit_task, change_state
from queuetie.removal import remove_tasks
from queuetie.removal_state import LEGACY_FIELDS, intent_digest, state_digest
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker
from unplanned_lifecycle_support import (
    UnplannedLifecycleCase, create, retained, managed, forbid_providers, IDENT, ALIAS,
)


class UnplannedLifecycleRecoveryTests(UnplannedLifecycleCase):
    def invoke(self, root, operation):
        return (remove_tasks(root, [ALIAS]) if operation == 'remove' else
                restore_task(root, ALIAS, reason='Restore captured unplanned scope'))

    def interrupt(self, root, operation='remove', *, step=2, after=False):
        count = 0
        def write(path, text):
            nonlocal count
            count += 1
            if count == step and not after:
                raise OSError('injected unplanned lifecycle interruption')
            atomic_write(path, text)
            if count == step and after:
                raise OSError('injected unplanned lifecycle interruption')
        with mock.patch('queuetie.operations.atomic_write', side_effect=write):
            with self.assertRaisesRegex(OSError, 'injected unplanned lifecycle'):
                self.invoke(root, operation)
        self.assertEqual(count, step)

    def test_sealed_removal_receipt_binds_history_and_all_configured_managed_inputs(self):
        initial = create(self.root, custom=True, crlf=True, views=True)
        self.interrupt(self.root)
        config = initial.config
        state = json.loads(config.state.read_text())
        receipt = state['pending_removal']
        self.assertEqual(receipt['schema'], 2)
        self.assertEqual(receipt['state_sha256'], state_digest(state))
        self.assertEqual(receipt['intent_sha256'], intent_digest(receipt))
        self.assertEqual(receipt['files'], config.names)
        self.assertEqual(set(receipt['unchanged']), {
            p.relative_to(config.root).as_posix() for p in config.managed_paths()
            if p not in (config.state, config.tasks)})
        self.assertNotIn('planning_events', receipt)
        self.assertNotIn('block', receipt)
        self.assertNotIn('disposition', receipt)
        self.assertEqual(state['planning_events'], initial.state['planning_events'])
        change_state(self.root, 'sync')
        self.assert_review_only(self.strict())

    def test_every_remove_restore_boundary_recovers_same_decision_and_success_history(self):
        for operation in ('remove', 'restore'):
            for recovery in ('sync', 'retry'):
                for step in range(1, 5):
                    for after in (False, True):
                        with self.subTest(operation=operation, recovery=recovery, step=step, after=after), tempfile.TemporaryDirectory() as d, forbid_providers():
                            root = Path(d)
                            initial = create(root, custom=True, crlf=True)
                            if operation == 'restore':
                                remove_tasks(root, [ALIAS])
                            self.interrupt(root, operation, step=step, after=after)
                            if recovery == 'retry' or step == 1 and not after:
                                self.invoke(root, operation)
                            else:
                                change_state(root, 'sync')
                            tracker = self.strict(root)
                            self.assert_review_only(tracker)
                            self.assertEqual(retained(tracker), retained(initial))
                            self.assertIsNone(tracker.state['pending_removal'])
                            self.assertIsNone(tracker.state['pending_lifecycle'])
                            self.assertEqual(sum(e['operation'] == operation for e in tracker.state['lifecycle']), 1)
                            if operation == 'remove':
                                restore_task(root, ALIAS)
                            tracker = self.strict(root)
                            self.assertEqual(tracker.catalogue_text, initial.catalogue_text)
                            self.assertEqual(tracker.config.tasks.stat().st_mode & 0o777, 0o640)
                            self.assertEqual(tracker.config.done.stat().st_mode & 0o777, 0o600)

    def test_changed_valid_planning_reason_is_refused_from_both_catalogue_generations(self):
        for after in (False, True):
            with self.subTest(after=after), tempfile.TemporaryDirectory() as d:
                root = Path(d)
                initial = create(root, completed_history=False)
                self.interrupt(root, after=after)
                path = initial.config.state
                original = path.read_bytes()
                state = json.loads(original)
                event = state['planning_events'][0]
                event['reason'] = event['source_context']['request']['reason'] = 'Concurrent historical rewrite'
                atomic_write(path, json.dumps(state))
                before = managed(root)
                with self.assertRaisesRegex(TaskError, 'retained state or decision history changed') as caught:
                    change_state(root, 'sync')
                self.assertEqual(caught.exception.code, 'conflict')
                self.assertEqual(managed(root), before)
                path.write_bytes(original)
                self.invoke(root, 'remove')
                self.assertEqual(retained(self.strict(root)), retained(initial))

    def test_changed_valid_note_and_selection_history_cannot_be_adopted_by_recovery(self):
        for field in ('note', 'selection', 'removal-time'):
            with self.subTest(field=field), tempfile.TemporaryDirectory() as d:
                root = Path(d)
                initial = create(root)
                change_state(root, 'select', ident='02.01', reason='Unrelated work')
                self.interrupt(root, after=True)
                path = initial.config.state
                original = path.read_bytes()
                state = json.loads(original)
                if field == 'note':
                    note = state['notes'][0]
                    note['message'] = 'Rewritten observation\n'
                    note['digest'] = digest(note['message'].encode('utf-8'))
                elif field == 'selection':
                    state['selections'][-1]['reason'] = 'Rewritten selection'
                    state['current']['reason'] = 'Rewritten selection'
                else:
                    stamp = '2026-01-01T12:00:00+00:00'
                    state['removed'][IDENT]['removed_at'] = stamp
                    state['lifecycle'][-1]['recorded_at'] = stamp
                    state['lifecycle'][-1]['archives'][IDENT]['removed_at'] = stamp
                atomic_write(path, json.dumps(state))
                before = managed(root)
                with self.assertRaises(TaskError):
                    change_state(root, 'sync')
                self.assertEqual(managed(root), before)
                path.write_bytes(original)
                change_state(root, 'sync')
                self.assert_review_only(self.strict(root))

    def test_changed_config_policy_journal_todo_and_review_inputs_are_not_overwritten(self):
        for key in ('config', 'policy', 'done', 'todo', 'review'):
            with self.subTest(key=key), tempfile.TemporaryDirectory() as d:
                root = Path(d)
                initial = create(root, custom=True, crlf=True, views=True)
                self.interrupt(root, after=True)
                config = initial.config
                path = {'config': config.config_file, 'policy': config.policy,
                        'done': config.done, 'todo': config.todo, 'review': root / 'reading/REVIEW.md'}[key]
                original = path.read_bytes() if path.exists() else None
                if key == 'policy':
                    path.write_text('{"schema":1,"optional_groups":[]}', encoding='utf-8')
                else:
                    path.write_bytes((original or b'') + b'\n# Independent edit after interruption\n')
                before = managed(root)
                with self.assertRaises(TaskError) as caught:
                    change_state(root, 'sync')
                self.assertEqual(caught.exception.code, 'conflict')
                self.assertEqual(managed(root), before)
                if original is None:
                    path.unlink()
                else:
                    path.write_bytes(original)
                change_state(root, 'sync')
                self.assertEqual(retained(self.strict(root)), retained(initial))

    def test_configured_task_and_journal_rebinding_during_pending_removal_is_refused(self):
        initial = create(self.root, custom=True)
        self.interrupt(self.root)
        config = initial.config
        raw = config.config_file.read_bytes()
        clone = self.root / 'other-tasks.md'
        clone.write_bytes(config.tasks.read_bytes())
        config.config_file.write_bytes(raw.replace(config.names['tasks'].encode(), b'other-tasks.md'))
        before = managed(self.root)
        with self.assertRaises(TaskError) as caught:
            change_state(self.root, 'sync')
        self.assertEqual(caught.exception.code, 'conflict')
        self.assertEqual(managed(self.root), before)
        config.config_file.write_bytes(raw)
        change_state(self.root, 'sync')
        self.assert_review_only(self.strict())

    def test_malformed_sealed_receipt_fields_and_partial_downgrades_are_refused(self):
        initial = create(self.root)
        self.interrupt(self.root)
        path = initial.config.state
        original = path.read_bytes()
        base = json.loads(original)
        mutations = [lambda r: r.update(schema=True), lambda r: r.update(schema=99),
                     lambda r: r.update(files=[]), lambda r: r.update(files={}),
                     lambda r: r.update(unchanged=[]), lambda r: r.update(unchanged={}),
                     lambda r: r.update(state_sha256=None), lambda r: r.update(intent_sha256='0'*64),
                     lambda r: r.pop('unchanged'), lambda r: r.pop('schema'),
                     lambda r: r.update(unexpected=True)]
        for mutation in mutations:
            with self.subTest(mutation=mutation):
                state = deepcopy(base)
                mutation(state['pending_removal'])
                atomic_write(path, json.dumps(state))
                before = managed(self.root)
                with self.assertRaises(TaskError):
                    change_state(self.root, 'sync')
                self.assertEqual(managed(self.root), before)
        path.write_bytes(original)
        change_state(self.root, 'sync')
        self.strict()

    def test_legacy_three_field_receipts_recover_without_fabricating_new_provenance(self):
        for after in (False, True):
            with self.subTest(after=after), tempfile.TemporaryDirectory() as d:
                root = Path(d)
                initialize(root)
                add_task(root, IDENT, title='Oldest archived definition', aliases=[ALIAS])
                self.interrupt(root, after=after)
                path = root / 'task-state.json'
                state = json.loads(path.read_text())
                state['pending_removal'] = {key: value for key, value in state['pending_removal'].items()
                                            if key in LEGACY_FIELDS}
                state = as_schema(state, 3)
                atomic_write(path, json.dumps(state))
                with forbid_providers():
                    change_state(root, 'sync')
                    tracker = Tracker(root)
                    # Settling a removal whose catalogue was not yet written is a
                    # membership change, which starts scope history (38.02).
                    self.assertEqual(tracker.state['schema'], 3 if after else 11)
                    self.assertEqual(tracker.status(ALIAS)['disposition'], 'planned')
                    self.assertIsNone(tracker.status(ALIAS)['planning_decision'])
                    restore_task(root, ALIAS)
                tracker = self.strict(root)
                self.assertNotIn('disposition', tracker.tasks[IDENT].metadata)
                first = next(e for e in tracker.status(ALIAS, history=True)['history'] if e['operation'] == 'remove')
                self.assertIsNone(first['operation_id'])
                self.assertEqual(first['source'], 'archive')

    def test_repeated_interruption_retains_one_removal_and_one_original_decision(self):
        initial = create(self.root, custom=True, crlf=True)
        self.interrupt(self.root)
        state = json.loads(initial.config.state.read_text())
        intent = deepcopy(state['pending_removal'])
        def stop_after_tasks(path, text):
            atomic_write(path, text)
            if path == initial.config.tasks:
                raise OSError('second interruption')
        with mock.patch('queuetie.operations.atomic_write', side_effect=stop_after_tasks):
            with self.assertRaises(OSError):
                change_state(self.root, 'sync')
        self.assertEqual(json.loads(initial.config.state.read_text())['pending_removal'], intent)
        change_state(self.root, 'sync')
        before = managed(self.root)
        self.invoke(self.root, 'remove')
        self.assertEqual(managed(self.root), before)
        tracker = self.strict()
        self.assertEqual(retained(tracker), retained(initial))
        self.assertEqual(sum(e['operation'] == 'remove' for e in tracker.state['lifecycle']), 1)

    def test_pending_operations_refuse_read_preview_and_unrelated_authoring_without_writes(self):
        initial = create(self.root)
        self.interrupt(self.root)
        operations = [lambda: Tracker(self.root),
                      lambda: remove_tasks(self.root, [ALIAS], dry_run=True),
                      lambda: remove_tasks(self.root, ['02.01']),
                      lambda: edit_task(self.root, '02.01', changes={'title': 'Unauthorized'}),
                      lambda: note_task(self.root, ALIAS, message='Not during recovery'),
                      lambda: restore_task(self.root, ALIAS)]
        for operation in operations:
            before = managed(self.root)
            with self.assertRaises(TaskError):
                operation()
            self.assertEqual(managed(self.root), before)
        self.invoke(self.root, 'remove')
        self.assertEqual(retained(self.strict()), retained(initial))

    def test_failed_derived_view_after_settlement_does_not_replay_over_new_edits(self):
        initial = create(self.root, views=True)
        def fail_review(path, text):
            if path == self.root.resolve() / 'reading/REVIEW.md':  # product writes canonical paths
                raise OSError('interrupted final review write')
            atomic_write(path, text)
        with mock.patch('queuetie.operations.atomic_write', side_effect=fail_review):
            with self.assertRaises(OSError):
                remove_tasks(self.root, [ALIAS])
        state = json.loads(initial.config.state.read_text())
        self.assertIsNone(state['pending_removal'])
        edit_task(self.root, '02.01', changes={'description': 'Later independent definition'})
        change_state(self.root, 'sync')
        tracker = self.strict()
        self.assert_review_only(tracker)
        self.assertEqual(tracker.tasks['02.01'].description, 'Later independent definition')
        self.assertEqual(retained(tracker), retained(initial))

    def test_interrupted_edit_sync_preserves_newer_definition_and_original_decisions(self):
        initial = create(self.root, views=True)
        def fail_todo(path, text):
            if path == self.root.resolve() / 'reading/REVIEW.md':  # product writes canonical paths
                raise OSError('interrupted edit view')
            atomic_write(path, text)
        with mock.patch('queuetie.operations.atomic_write', side_effect=fail_todo):
            with self.assertRaises(OSError):
                edit_task(self.root, ALIAS, changes={'description': 'Accepted revised review scope'})
        edit_task(self.root, ALIAS, changes={'title': 'Later title'})
        change_state(self.root, 'sync')
        tracker = self.strict()
        self.assert_review_only(tracker)
        self.assertEqual(tracker.tasks[IDENT].description, 'Accepted revised review scope')
        self.assertEqual(tracker.tasks[IDENT].title, 'Later title')
        self.assertEqual(retained(tracker), retained(initial))

    def test_interrupted_note_exact_key_retry_appends_once_without_a_planning_decision(self):
        initial = create(self.root)
        def stop_state(path, text):
            atomic_write(path, text)
            if path == initial.config.state:
                raise OSError('uncertain note publication')
        with mock.patch('queuetie.operations.atomic_write', side_effect=stop_state):
            with self.assertRaises(OSError):
                note_task(self.root, ALIAS, message='Accepted progress observation', request_id='uncertain-note')
        note_task(self.root, ALIAS, message='Accepted progress observation', request_id='uncertain-note')
        tracker = self.strict()
        self.assert_review_only(tracker)
        self.assertEqual(sum(n['request_id'] == 'uncertain-note' for n in tracker.state['notes']), 1)
        self.assertEqual(tracker.state['planning_events'], initial.state['planning_events'])
        self.assertEqual(tracker.file_bytes('done'), initial.file_bytes('done'))
