"""13.04: exact native requests survive lifecycle, snapshots and recovery.

Providers are deliberately unavailable/rejecting. Any discovery or provider import
raises immediately; these are structural durability tests, not provider validation.
"""
from __future__ import annotations

from contextlib import ExitStack
from copy import deepcopy
import builtins
import importlib
import importlib.metadata
import importlib.util
import json
from pathlib import Path
import stat
import tempfile
from unittest import mock

from queuetie.authoring import EditorRevision, _signature
from queuetie.catalogue import read_tasks, serialize_metadata
from queuetie.completion_state import digest
from queuetie.errors import TaskError
from queuetie.journal import read_journal
from queuetie.lifecycle import reopen_task, restore_task
from queuetie.operations import add_task, change_state, done_task, edit_task, initialize
from queuetie.removal import remove_tasks, _span
from queuetie.snapshots import capture_project
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker
from queuetie.validation import check_project
from test_product import ProductCase

PAIR = {'provider': 'example', 'spec': '  historical-request-UNIQUE\ufeff café\u0301 🧠\r\n\t${MODEL}\n<!-- task: -->  '}
PATHS = {'tasks': 'planning/All Tasks.md', 'todo': 'views/Open.md',
         'done': 'history/Done.md', 'state': '.queuetie/State.json',
         'policy': '.queuetie/Policy.json'}


def provider_name(name):
    return (name.split('.')[0] in {'example', 'codex', 'claude', 'grok', 'kimi', 'deepseek'}
            or name.startswith(('queuetie.provider', 'queuetie.plugins')))


class ModelLifecycleCase(ProductCase):
    def setUp(self):
        super().setUp()
        stack = ExitStack()
        self.addCleanup(stack.close)
        original_import = builtins.__import__
        original_dynamic = importlib.import_module
        original_spec = importlib.util.spec_from_file_location

        def guarded_import(name, *args, **kwargs):
            if provider_name(name):
                raise AssertionError('provider import forbidden in lifecycle: ' + name)
            return original_import(name, *args, **kwargs)

        def guarded_dynamic(name, *args, **kwargs):
            if provider_name(name):
                raise AssertionError('provider import forbidden in lifecycle: ' + name)
            return original_dynamic(name, *args, **kwargs)

        def guarded_spec(name, location=None, *args, **kwargs):
            if provider_name(name) or location is not None and any(
                    part in {'providers', 'provider_plugins'} for part in Path(location).parts):
                raise AssertionError('provider file loading forbidden in lifecycle')
            return original_spec(name, location, *args, **kwargs)

        stack.enter_context(mock.patch('builtins.__import__', new=guarded_import))
        stack.enter_context(mock.patch('importlib.import_module', new=guarded_dynamic))
        stack.enter_context(mock.patch('importlib.util.spec_from_file_location', new=guarded_spec))
        stack.enter_context(mock.patch('importlib.metadata.entry_points',
                                       side_effect=AssertionError('provider discovery forbidden in lifecycle')))

    def create(self, root=None, *, custom=False, crlf=False, pair=PAIR):
        root = root or self.root
        initialize(root, paths=PATHS if custom else None)
        add_task(root, '01.01', title='Retain café 雪', description='Keep task prose and notes.',
                 aliases=['historical'], model_override=deepcopy(pair))
        add_task(root, '01.02', title='Independent item')
        tracker = Tracker(root)
        if crlf:
            atomic_write(tracker.config.tasks, tracker.catalogue_text.replace('\n', '\r\n'))
        with tracker.config.done.open('ab') as stream:
            stream.write(b'\nHandwritten history must remain.\n')
        tracker.config.tasks.chmod(0o640)
        tracker.config.done.chmod(0o600)
        change_state(root, 'sync')
        return Tracker(root)

    def pair(self, tracker, ident='01.01'):
        task = tracker.tasks.get(ident) or tracker._archived_tasks[ident]
        return task.metadata.get('model_override')

    def managed(self, root=None):
        from queuetie.config import Config
        config = Config.load(root or self.root)
        return {str(p.relative_to(config.root)): (p.read_bytes(), p.stat().st_mtime_ns,
                stat.S_IMODE(p.stat().st_mode)) for p in config.managed_paths() if p.exists()}

    def invoke(self, root, operation):
        if operation == 'done':
            return done_task(root, 'historical', message='Evidence explicitly supplied by the user.')
        if operation == 'reopen':
            return reopen_task(root, 'historical', reason='Recheck the claim')
        if operation == 'remove':
            return remove_tasks(root, ['historical'])
        return restore_task(root, 'historical', reason='Restore archived request')

    def setup_operation(self, root, operation, *, custom=False, crlf=False):
        tracker = self.create(root, custom=custom, crlf=crlf)
        if operation == 'reopen':
            done_task(root, '01.01', message='Original completion.')
        if operation == 'restore':
            remove_tasks(root, ['01.01'])
        return Tracker(root)

    def interrupt(self, root, operation, *, step=2, after=False):
        counter = 0

        def write(path, text):
            nonlocal counter
            counter += 1
            if counter == step and not after:
                raise OSError('injected model lifecycle interruption')
            atomic_write(path, text)
            if counter == step and after:
                raise OSError('injected model lifecycle interruption')

        with mock.patch('queuetie.operations.atomic_write', side_effect=write):
            with self.assertRaisesRegex(OSError, 'model lifecycle interruption'):
                self.invoke(root, operation)
        self.assertEqual(counter, step)


class ModelLifecycleTests(ModelLifecycleCase):
    def test_guard_rejects_discovery_import_and_file_loading(self):
        with self.assertRaisesRegex(AssertionError, 'provider discovery'):
            importlib.metadata.entry_points(group='queuetie.providers')
        with self.assertRaisesRegex(AssertionError, 'provider import'):
            importlib.import_module('queuetie.provider_plugins.example')
        with self.assertRaisesRegex(AssertionError, 'provider file loading'):
            importlib.util.spec_from_file_location('opaque_name', self.root / 'providers/example.py')

    def test_complete_reopen_repeated_cycles_preserve_raw_request_and_prose(self):
        tracker = self.create(crlf=True)
        original = tracker.catalogue_text
        metadata = deepcopy(tracker.tasks['01.01'].metadata)
        for cycle in range(3):
            finished = done_task(self.root, 'historical', message='Repeated exact evidence.')
            self.assertEqual(finished.tasks['01.01'].metadata, metadata)
            self.assertEqual(finished.catalogue_text, original.replace('- [ ] **01.01', '- [x] **01.01'))
            journal = finished.config.done.read_bytes()
            reopened, _ = reopen_task(self.root, 'historical', reason=f'Recheck cycle {cycle}')
            self.assertEqual(reopened.catalogue_text, original)
            self.assertEqual(self.pair(reopened), PAIR)
            self.assertEqual(reopened.config.done.read_bytes(), journal)
        self.assertEqual(len(read_journal(tracker.config.done).records), 3)
        self.assertEqual(stat.S_IMODE(tracker.config.tasks.stat().st_mode), 0o640)
        self.assertEqual(stat.S_IMODE(tracker.config.done.stat().st_mode), 0o600)
        check_project(Tracker(self.root), generated=True, strict_evidence=True)

    def test_no_message_completion_does_not_invent_model_execution_evidence(self):
        tracker = self.create()
        finished = done_task(self.root, '01.01', no_message=True)
        self.assertEqual(self.pair(finished), PAIR)
        journal = read_journal(tracker.config.done)
        self.assertNotIn('historical-request-UNIQUE', journal.text)
        self.assertNotIn('model_override', journal.text)
        event, = finished.state['completions']['01.01']
        self.assertEqual(set(event), {'cycle', 'digest', 'recorded_at', 'head'})
        self.assertEqual(event['digest'], digest(journal.records[0].payload.encode('utf-8')))

    def test_pending_and_completed_remove_restore_round_trip_exact_blocks(self):
        for completed in (False, True):
            with self.subTest(completed=completed), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                tracker = self.create(root, custom=True, crlf=True)
                if completed:
                    done_task(root, '01.01', message='Measured evidence only.')
                tracker = Tracker(root)
                original = tracker.catalogue_text
                start, end = _span(tracker, '01.01')
                journal = tracker.config.done.read_bytes()
                ledger = deepcopy(tracker.state.get('completions', {}))
                removed, _ = remove_tasks(root, ['historical'], allow_done=completed)
                archive = removed.state['removed']['01.01']
                self.assertEqual(archive['block'], original[start:end])
                self.assertEqual(self.pair(removed), PAIR)
                self.assertEqual(removed.state['lifecycle'][-1]['archives']['01.01'], archive)
                restored, _ = restore_task(root, 'historical')
                self.assertEqual(restored.catalogue_text, original)
                self.assertEqual(self.pair(restored), PAIR)
                self.assertEqual(restored.state['completions'], ledger)
                self.assertEqual(restored.config.done.read_bytes(), journal)
                self.assertEqual(stat.S_IMODE(restored.config.tasks.stat().st_mode), 0o640)
                self.assertFalse((root / 'TASKS.md').exists())

    def test_absent_and_now_rejecting_plugin_never_controls_restore(self):
        self.create(pair={'provider': 'no-such-provider', 'spec': 'old deployment'})
        remove_tasks(self.root, ['01.01'])
        restored, _ = restore_task(self.root, '01.01')
        self.assertEqual(self.pair(restored)['provider'], 'no-such-provider')
        plugin = self.root / '.queuetie/providers/no-such-provider.py'
        plugin.parent.mkdir(parents=True)
        plugin.write_text("raise RuntimeError('provider now rejects all historical specs')\n", encoding='utf-8')
        remove_tasks(self.root, ['01.01'])
        restored, _ = restore_task(self.root, '01.01')
        self.assertEqual(self.pair(restored)['spec'], 'old deployment')

    def test_maximum_multibyte_spec_survives_all_lifecycle_operations(self):
        pair = dict(provider='example', spec='🧠' * 4096)
        self.create(pair=pair)
        done_task(self.root, '01.01', no_message=True)
        reopen_task(self.root, '01.01', reason='Recheck')
        remove_tasks(self.root, ['01.01'])
        restored, _ = restore_task(self.root, '01.01')
        self.assertEqual(self.pair(restored), pair)
        self.assertEqual(len(self.pair(restored)['spec'].encode('utf-8')), 16384)

    def test_legacy_archives_without_override_remain_absent_through_upgrade(self):
        tracker = self.create(pair=None)
        removed, _ = remove_tasks(self.root, ['01.01'])
        legacy = deepcopy(removed.state)
        legacy['schema'] = 3
        for key in ('completions', 'pending_completion', 'lifecycle', 'pending_lifecycle'):
            legacy.pop(key, None)
        tracker.config.state.write_text(json.dumps(legacy), encoding='utf-8')
        restored, _ = restore_task(self.root, 'historical')
        self.assertNotIn('model_override', restored.tasks['01.01'].metadata)
        self.assertEqual(restored.state['lifecycle'][0]['source'], 'archive')
        self.assertIsNone(restored.state['lifecycle'][0]['operation_id'])
        done_task(self.root, '01.01', no_message=True)
        reopened, _ = reopen_task(self.root, '01.01', reason='Recheck legacy')
        self.assertNotIn('model_override', reopened.tasks['01.01'].metadata)

    def test_each_retirement_keeps_its_own_override_not_a_later_choice(self):
        self.create()
        remove_tasks(self.root, ['01.01'])
        first = deepcopy(Tracker(self.root).state['lifecycle'][0]['archives']['01.01'])
        restore_task(self.root, '01.01')
        new = dict(provider='other', spec='different future request')
        edit_task(self.root, '01.01', changes={'model_override': new})
        remove_tasks(self.root, ['01.01'])
        restored, _ = restore_task(self.root, '01.01')
        events = restored.state['lifecycle']
        self.assertEqual(events[0]['archives']['01.01'], first)
        self.assertEqual(read_tasks(restored.config.tasks, text=first['block'])['01.01'].metadata['model_override'], PAIR)
        self.assertEqual(read_tasks(restored.config.tasks, text=events[2]['archives']['01.01']['block'])['01.01'].metadata['model_override'], new)
        self.assertEqual(self.pair(restored), new)

    def test_selection_deferral_and_retired_alias_reservations_are_preserved(self):
        self.create()
        change_state(self.root, 'select', ident='01.01')
        change_state(self.root, 'select', clear=True)
        change_state(self.root, 'defer', ident='01.01', reason='Wait for review', indefinite=True)
        before = Tracker(self.root)
        removed, _ = remove_tasks(self.root, ['historical'])
        saved = self.managed()
        with self.assertRaises(TaskError):
            add_task(self.root, '01.01', title='Cannot reuse', model_override=PAIR)
        with self.assertRaises(TaskError):
            add_task(self.root, '01.03', title='Cannot steal alias', aliases=['historical'])
        self.assertEqual(self.managed(), saved)
        self.assertEqual(removed.state['selections'], before.state['selections'])
        self.assertEqual(removed.state['removed']['01.01']['deferral'], before.state['deferrals']['01.01'])
        restored, _ = restore_task(self.root, 'historical')
        self.assertNotIn('01.01', restored.state['deferrals'])
        self.assertEqual(self.pair(restored), PAIR)

    def test_lifecycle_previews_include_pair_without_writes_or_reserved_events(self):
        self.create()
        before = self.managed()
        proposed, report = remove_tasks(self.root, ['historical'], dry_run=True)
        self.assertEqual(self.pair(proposed), PAIR)
        self.assertNotIn('model_override', report['fields']['01.01'])
        self.assertEqual(self.managed(), before)
        remove_tasks(self.root, ['01.01'])
        before = self.managed()
        restored, report = restore_task(self.root, 'historical', dry_run=True)
        self.assertEqual(self.pair(restored), PAIR)
        self.assertIsNone(report['operation_id'])
        self.assertEqual(self.managed(), before)
        restore_task(self.root, '01.01')
        before = self.managed()
        completed = done_task(self.root, '01.01', message='Preview evidence.', dry_run=True)
        self.assertEqual(self.pair(completed), PAIR)
        self.assertEqual(self.managed(), before)
        done_task(self.root, '01.01', message='Actual evidence.')
        before = self.managed()
        reopened, _ = reopen_task(self.root, '01.01', reason='Preview recheck', dry_run=True)
        self.assertEqual(self.pair(reopened), PAIR)
        self.assertEqual(self.managed(), before)

    def test_structurally_invalid_archived_override_is_not_exempt_from_validation(self):
        self.create()
        removed, _ = remove_tasks(self.root, ['01.01'])
        original = deepcopy(removed.state)
        for pair in (None, {'provider': 'example'}, {'provider': 'example', 'spec': ''}):
            state = deepcopy(original)
            archive = state['removed']['01.01']
            task = read_tasks(removed.config.tasks, text=archive['block'])['01.01']
            metadata = deepcopy(task.metadata)
            metadata['model_override'] = pair
            archive['block'] = (archive['block'][:task.metadata_start] + json.dumps(metadata, ensure_ascii=True)
                                + archive['block'][task.metadata_end:])
            state['lifecycle'][-1]['archives']['01.01'] = deepcopy(archive)
            removed.config.state.write_text(json.dumps(state), encoding='utf-8')
            before = self.managed()
            with self.subTest(pair=pair), self.assertRaises(TaskError):
                restore_task(self.root, '01.01')
            self.assertEqual(self.managed(), before)
        removed.config.state.write_text(json.dumps(original), encoding='utf-8')
        self.assertEqual(self.pair(restore_task(self.root, '01.01')[0]), PAIR)


class ModelDefinitionSnapshotTests(ModelLifecycleCase):
    def test_project_snapshot_binds_exact_native_metadata_bytes(self):
        tracker = self.create(custom=True, crlf=True)
        captured = capture_project(self.root)
        original = captured.files[tracker.config.tasks]
        edit_task(self.root, '01.01', changes={'model_override': dict(provider='other', spec='later')})
        current = capture_project(self.root)
        self.assertNotEqual(digest(original), digest(current.files[tracker.config.tasks]))
        old = read_tasks(tracker.config.tasks, text=original.decode('utf-8'))['01.01']
        self.assertEqual(old.metadata['model_override'], PAIR)
        self.assertEqual(self.pair(tracker), PAIR)
        self.assertEqual(tracker.file_bytes('tasks'), original)

    def test_editor_revision_detects_only_provider_or_spec_change_for_edit_done_and_note(self):
        for operation in ('edit', 'done', 'note'):
            for change in ('provider', 'spec', 'clear'):
                with self.subTest(operation=operation, change=change), tempfile.TemporaryDirectory() as directory:
                    root = Path(directory)
                    tracker = self.create(root)
                    revision = EditorRevision(root.resolve(), operation, 'historical', False,
                        tracker.config.raw, tracker.policy_bytes, _signature(tracker, 'historical', False))
                    changed = deepcopy(PAIR)
                    changed[change if change != 'clear' else 'spec'] = 'different'
                    edit_task(root, '01.01', changes={'model_override': None if change == 'clear' else changed})
                    before = self.managed(root)
                    with self.assertRaisesRegex(TaskError, 'target changed'):
                        revision.validate(Tracker(root), operation=operation, ident='historical')
                    self.assertEqual(self.managed(root), before)

    def test_editor_revision_is_detached_and_unrelated_model_edit_does_not_conflict(self):
        tracker = self.create()
        signature = _signature(tracker, 'historical', False)
        revision = EditorRevision(self.root.resolve(), 'edit', 'historical', False,
                                  tracker.config.raw, tracker.policy_bytes, signature)
        edit_task(self.root, '01.02', changes={'model_override': dict(provider='other', spec='independent')})
        revision.validate(Tracker(self.root), operation='edit', ident='historical')
        remove_tasks(self.root, ['01.01'])
        archived = Tracker(self.root)
        captured = _signature(archived, 'historical', False)
        old = deepcopy(captured)
        archived.state['removed']['01.01']['block'] += 'Changed caller memory.'
        self.assertEqual(captured, old)

    def test_gate_sequence_revision_includes_closing_gate_override(self):
        from queuetie.sequence_ops import change_sequence
        tracker = self.create()
        add_task(self.root, 'G01.1', title='Closing gate', model_override=PAIR)
        change_sequence(self.root, 'add', 'delivery', title='Delivery', items=['01.01', '01.02', 'G01.1'])
        tracker = Tracker(self.root)
        signature = _signature(tracker, 'delivery', True)
        edit_task(self.root, 'G01.1', changes={'model_override': dict(provider='other', spec='new gate')})
        self.assertNotEqual(signature, _signature(Tracker(self.root), 'delivery', True))


class ModelLifecycleRecoveryTests(ModelLifecycleCase):
    def test_before_after_every_stage_exact_retry_and_sync_with_provider_work_forbidden(self):
        for operation, stages in (('done', 5), ('reopen', 4), ('remove', 4), ('restore', 4)):
            for step in range(1, stages + 1):
                for after in (False, True):
                    for recovery in ('sync', 'retry'):
                        with self.subTest(operation=operation, step=step, after=after, recovery=recovery), tempfile.TemporaryDirectory() as directory:
                            root = Path(directory)
                            tracker = self.setup_operation(root, operation, custom=True, crlf=True)
                            journal_before = tracker.config.done.read_bytes()
                            block_before = (tracker.tasks.get('01.01') or tracker._archived_tasks['01.01']).body
                            self.interrupt(root, operation, step=step, after=after)
                            state = json.loads(tracker.config.state.read_bytes())
                            if any(state.get(k) for k in ('pending_completion', 'pending_removal', 'pending_lifecycle')):
                                before = self.managed(root)
                                with self.assertRaises(TaskError):
                                    Tracker(root)
                                self.assertEqual(self.managed(root), before)
                            if recovery == 'sync':
                                change_state(root, 'sync')
                                if step == 1 and not after:
                                    self.invoke(root, operation)
                            else:
                                self.invoke(root, operation)
                            final = Tracker(root)
                            self.assertEqual(self.pair(final), PAIR)
                            final_task = final.tasks.get('01.01') or final._archived_tasks['01.01']
                            expected_body = block_before
                            if operation == 'done':
                                expected_body = expected_body.replace('- [ ] **01.01', '- [x] **01.01')
                            if operation == 'reopen':
                                expected_body = expected_body.replace('- [x] **01.01', '- [ ] **01.01')
                            self.assertEqual(final_task.body, expected_body)
                            for key in ('pending_completion', 'pending_removal', 'pending_lifecycle'):
                                self.assertIsNone(final.state.get(key))
                            if operation != 'done':
                                self.assertEqual(final.config.done.read_bytes(), journal_before)
                            else:
                                self.assertEqual(len(read_journal(final.config.done).records), 1)
                            check_project(final, generated=True, strict_evidence=True)
                            self.assertEqual(final.config.todo.read_bytes(), final.markdown().encode('utf-8'))
                            self.assertEqual(stat.S_IMODE(final.config.tasks.stat().st_mode), 0o640)

    def test_pending_receipts_bind_pair_by_full_definition_hash_or_exact_block(self):
        for operation in ('done', 'reopen', 'remove', 'restore'):
            with self.subTest(operation=operation), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                tracker = self.setup_operation(root, operation)
                original = tracker.config.tasks.read_bytes()
                self.interrupt(root, operation, step=2)
                state = json.loads(tracker.config.state.read_bytes())
                if operation == 'remove':
                    receipt = state['pending_removal']
                    self.assertEqual(receipt['before_sha256'], digest(original))
                    archive = state['removed']['01.01']['block']
                    self.assertEqual(read_tasks(tracker.config.tasks, text=archive)['01.01'].metadata['model_override'], PAIR)
                else:
                    receipt = state['pending_completion' if operation == 'done' else 'pending_lifecycle']
                    self.assertEqual(receipt['before']['tasks'], digest(original))
                    if operation == 'restore':
                        block = receipt['edits'][0]['after']
                        self.assertEqual(read_tasks(tracker.config.tasks, text=block)['01.01'].metadata['model_override'], PAIR)
                    if operation == 'done':
                        self.assertNotIn('model_override', receipt['event'])
                        self.assertNotIn('historical-request-UNIQUE', receipt['payload'])
                change_state(root, 'sync')
                self.assertEqual(self.pair(Tracker(root)), PAIR)

    def test_model_only_live_edits_refuse_recovery_without_overwriting_inputs(self):
        for operation in ('done', 'reopen', 'remove'):
            with self.subTest(operation=operation), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                tracker = self.setup_operation(root, operation)
                self.interrupt(root, operation, step=2)
                original = tracker.config.tasks.read_bytes()
                tracker.config.tasks.write_bytes(original.replace(b'historical-request-UNIQUE', b'changed-request-UNIQUE'))
                before = self.managed(root)
                with self.assertRaises(TaskError):
                    change_state(root, 'sync')
                self.assertEqual(self.managed(root), before)
                tracker.config.tasks.write_bytes(original)
                change_state(root, 'sync')
                self.assertEqual(self.pair(Tracker(root)), PAIR)

    def test_changed_archive_after_catalogue_publication_is_bound_to_before_hash(self):
        for change in ('provider', 'spec', 'clear', 'escaping'):
            with self.subTest(change=change), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                tracker = self.create(root, crlf=True)
                self.interrupt(root, 'remove', step=2, after=True)
                original = tracker.config.state.read_bytes()
                state = json.loads(original)
                archive = state['removed']['01.01']
                task = read_tasks(tracker.config.tasks, text=archive['block'])['01.01']
                metadata = deepcopy(task.metadata)
                if change == 'clear':
                    del metadata['model_override']
                elif change != 'escaping':
                    metadata['model_override'][change] = 'changed'
                encoded = serialize_metadata(metadata)
                if change == 'escaping':
                    encoded = encoded.replace('historical-request-UNIQUE', r'\u0068istorical-request-UNIQUE')
                archive['block'] = archive['block'][:task.metadata_start] + encoded + archive['block'][task.metadata_end:]
                state['lifecycle'][-1]['archives']['01.01'] = deepcopy(archive)
                tracker.config.state.write_text(json.dumps(state), encoding='utf-8')
                before = self.managed(root)
                with self.assertRaisesRegex(TaskError, 'removal archive changed') as caught:
                    change_state(root, 'sync')
                self.assertEqual(caught.exception.code, 'conflict')
                self.assertEqual(self.managed(root), before)
                tracker.config.state.write_bytes(original)
                change_state(root, 'sync')
                restored, _ = restore_task(root, '01.01')
                self.assertEqual(self.pair(restored), PAIR)

    def test_reverse_order_batch_removal_reconstructs_adjacent_blocks_and_ignores_fenced_markers(self):
        tracker = self.create(crlf=True)
        edit_task(self.root, '01.02', changes={'model_override': dict(provider='other', spec='second')})
        text = Tracker(self.root).catalogue_text + '\r\n```markdown\r\n<a id="todo-01-01"></a>\r\n```\r\n'
        atomic_write(tracker.config.tasks, text)
        before = Tracker(self.root).catalogue_text
        count = 0

        def write(path, value):
            nonlocal count
            count += 1
            atomic_write(path, value)
            if count == 2:
                raise OSError('batch interruption')

        with mock.patch('queuetie.operations.atomic_write', side_effect=write), self.assertRaises(OSError):
            remove_tasks(self.root, ['01.02', '01.01'])
        change_state(self.root, 'sync')
        restore_task(self.root, '01.02')
        restored, _ = restore_task(self.root, '01.01')
        self.assertEqual(restored.catalogue_text, before)
        self.assertEqual(self.pair(restored), PAIR)
        self.assertEqual(self.pair(restored, '01.02'), {'provider': 'other', 'spec': 'second'})

    def test_recovery_reinterruption_retains_exact_request_and_event_once(self):
        for operation in ('done', 'reopen', 'remove', 'restore'):
            with self.subTest(operation=operation), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                tracker = self.setup_operation(root, operation)
                self.interrupt(root, operation, step=2)

                def write(path, text):
                    atomic_write(path, text)
                    if path == tracker.config.tasks:
                        raise OSError('second interruption')

                with mock.patch('queuetie.operations.atomic_write', side_effect=write), self.assertRaises(OSError):
                    change_state(root, 'sync')
                change_state(root, 'sync')
                finished = Tracker(root)
                self.assertEqual(self.pair(finished), PAIR)
                if operation == 'done':
                    self.assertEqual(len(finished.state['completions']['01.01']), 1)
                else:
                    self.assertEqual(sum(e['operation'] == operation for e in finished.state['lifecycle']), 1)

    def test_changed_restore_archive_cannot_replace_receipted_definition(self):
        tracker = self.setup_operation(self.root, 'restore')
        self.interrupt(self.root, 'restore', step=2)
        original = tracker.config.state.read_bytes()
        state = json.loads(original)
        archive = state['removed']['01.01']
        archive['block'] = archive['block'].replace('historical-request-UNIQUE', 'changed-request-UNIQUE')
        state['lifecycle'][-1]['archives']['01.01'] = deepcopy(archive)
        tracker.config.state.write_text(json.dumps(state), encoding='utf-8')
        before = self.managed()
        with self.assertRaises(TaskError):
            change_state(self.root, 'sync')
        self.assertEqual(self.managed(), before)
        tracker.config.state.write_bytes(original)
        change_state(self.root, 'sync')
        self.assertEqual(self.pair(Tracker(self.root)), PAIR)
