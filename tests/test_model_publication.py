"""13.07: unlocked model preflight, optimistic fields, and durable whole-pair edits."""
from __future__ import annotations
from contextlib import contextmanager
from dataclasses import FrozenInstanceError
import fcntl
import io
import json
import multiprocessing
import os
from pathlib import Path
import stat
import tempfile
from unittest import mock

from queuetie.errors import TaskError
from queuetie.lifecycle import reopen_task, restore_task
from queuetie.model_authoring import capture_model_input
from queuetie.model_publication import ModelProposal, ModelPublicationRevision
from queuetie.operations import add_task, change_state, done_task, edit_task, initialize
from queuetie.removal import remove_tasks
from queuetie.storage import atomic_write, state_lock
from queuetie.tracker import Tracker
from queuetie.validation import check_project
from test_product import ProductCase


def pair(spec='new', provider='example'):
    return {'provider': provider, 'spec': spec}


def worker_edit(root, connection, changes, *, preflight):
    """Explicit pipe barriers prove progress; timeouts are hang guards only."""
    try:
        def hook(proposal):
            connection.send(('prepared', proposal.requests[0].spec))
            assert connection.poll(20), 'parent did not release preflight'
            assert connection.recv() == 'release'
        result = edit_task(root, 'first', changes=changes, _model_validator=hook if preflight else None)
        connection.send(('success', result.tasks['01.01'].metadata))
    except BaseException as error:
        connection.send(('error', type(error).__name__, getattr(error, 'code', None), str(error)))
    finally:
        connection.close()


class ModelPublicationTests(ProductCase):
    def setUp(self):
        super().setUp()
        self.setup_tasks()
        edit_task(self.root, '01.01', changes={'model_override': pair('old'), 'aliases': ['first']})

    def current(self):
        return Tracker(self.root).tasks['01.01'].metadata.get('model_override')

    def captured(self, **kwargs):
        return capture_model_input(self.root, provider='example', spec='proposed', edit_targets=('first',), **kwargs)

    def checked(self):
        check_project(Tracker(self.root), generated=True, strict_evidence=True)

    def test_hook_sees_immutable_exact_pairs_in_requested_batch_order(self):
        request = pair('  café\r\n\t-->\ufeff🧠\x01 ')
        seen = []
        def hook(proposal):
            self.assertEqual(proposal.operation, 'edit')
            self.assertEqual([r.task for r in proposal.requests], ['01.02', '01.01'])
            self.assertEqual([r.spec for r in proposal.requests], [request['spec']]*2)
            self.assertIsInstance(proposal.config, bytes)
            self.assertFalse(hasattr(proposal, 'tracker'))
            for target, attr, value in [(proposal, 'operation', 'add'), (proposal.requests[0], 'spec', 'tamper')]:
                with self.assertRaises(FrozenInstanceError):
                    setattr(target, attr, value)
            seen.append(proposal)
        result = edit_task(self.root, '01.02', also=['first'], changes={'model_override': request}, _model_validator=hook)
        self.assertEqual(len(seen), 1)
        self.assertEqual(result.tasks['01.01'].metadata['model_override'], request)
        self.checked()

    def test_rejection_and_cancellation_publish_nothing_or_create_no_lock(self):
        (self.root/'.task-state.lock').unlink()
        before = self.files()
        for error in (TaskError('rejected'), KeyboardInterrupt(), OSError('worker failed')):
            with self.subTest(error=type(error).__name__):
                with self.assertRaises(type(error)):
                    edit_task(self.root, 'first', changes={'model_override': pair()},
                              _model_validator=mock.Mock(side_effect=error))
                self.assertEqual(before, self.files())
                self.assertFalse((self.root/'.task-state.lock').exists())

    def test_invalid_full_generation_never_calls_hook(self):
        before = self.files()
        for changes in ({'model_override': pair(), 'requires': ['01.01']},
                        {'model_override': pair(), 'parent': '01.01'},
                        {'model_override': pair('')}, {'model_override': pair(), 'priority': -1}):
            with self.subTest(changes=changes):
                hook = mock.Mock()
                with self.assertRaises(TaskError):
                    edit_task(self.root, 'first', changes=changes, _model_validator=hook)
                hook.assert_not_called()
                self.assertEqual(before, self.files())

    def test_hook_requires_a_callable_and_none_result(self):
        before = self.files()
        for hook in (object(), lambda _: {'ok': True}, lambda _: False):
            with self.assertRaises(TaskError):
                edit_task(self.root, 'first', changes={'model_override': pair()}, _model_validator=hook)
            self.assertEqual(self.files(), before)

    def test_clear_unrelated_edits_and_model_free_add_never_call_hook(self):
        hook = mock.Mock(side_effect=AssertionError('no model to validate'))
        edit_task(self.root, 'first', changes={'title': 'Independent'}, _model_validator=hook)
        edit_task(self.root, 'first', changes={'model_override': None}, _model_validator=hook)
        add_task(self.root, '02.01', title='Default', _model_validator=hook)
        hook.assert_not_called()
        self.checked()

    def test_identical_pair_validates_once_but_remains_byte_mtime_noop(self):
        before = self.files()
        hook = mock.Mock(return_value=None)
        edit_task(self.root, 'first', changes={'model_override': pair('old')}, _model_validator=hook)
        hook.assert_called_once()
        self.assertEqual(before, self.files())

    def test_hook_runs_with_no_reader_or_writer_lock(self):
        def hook(_):
            fd = os.open(self.root/'.task-state.lock', os.O_RDWR)
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            finally:
                os.close(fd)
            edit_task(self.root, '01.02', changes={'title': 'Independent writer'})
        edit_task(self.root, 'first', changes={'model_override': pair()}, _model_validator=hook)
        self.assertEqual(Tracker(self.root).tasks['01.02'].title, 'Independent writer')

    def test_independent_same_task_fields_rebase_without_loss(self):
        def hook(_):
            edit_task(self.root, '01.01', changes={'title': 'Retained', 'priority': 3, 'labels': ['keep']})
        edited = edit_task(self.root, 'first', changes={'model_override': pair()}, _model_validator=hook)
        task = edited.tasks['01.01']
        self.assertEqual((task.title, task.metadata['priority'], task.metadata['labels']), ('Retained', 3, ['keep']))
        self.assertEqual(self.current(), pair())
        self.checked()

    def test_same_field_changes_are_conflicts_not_last_writer_wins_after_validation(self):
        for replacement in (pair('other', 'another'), None):
            with self.subTest(replacement=replacement):
                edit_task(self.root, '01.01', changes={'model_override': pair('old')})
                def hook(_):
                    edit_task(self.root, '01.01', changes={'model_override': replacement})
                with self.assertRaises(TaskError) as failure:
                    edit_task(self.root, 'first', changes={'model_override': pair()}, _model_validator=hook)
                self.assertEqual(failure.exception.code, 'conflict')
                self.assertEqual(self.current(), replacement)
                self.checked()

    def test_other_explicitly_edited_fields_are_also_guarded(self):
        def hook(_):
            edit_task(self.root, 'first', changes={'title': 'Other author'})
        with self.assertRaisesRegex(TaskError, 'edited fields'):
            edit_task(self.root, 'first', changes={'title': 'Mine', 'model_override': pair()}, _model_validator=hook)
        self.assertEqual(self.current(), pair('old'))
        self.assertEqual(Tracker(self.root).tasks['01.01'].title, 'Other author')

    def test_target_alias_retargeting_cannot_redirect_preflight(self):
        def hook(_):
            edit_task(self.root, '01.01', changes={'aliases': []})
            edit_task(self.root, '01.02', changes={'aliases': ['first']})
        with self.assertRaisesRegex(TaskError, 'reference changed'):
            edit_task(self.root, 'first', changes={'model_override': pair()}, _model_validator=hook)
        self.assertIsNone(Tracker(self.root).tasks['01.02'].metadata.get('model_override'))
        self.assertEqual(self.current(), pair('old'))

    def test_dependency_and_parent_alias_bindings_are_pinned(self):
        add_task(self.root, '02.01', title='Third')
        for field in ('requires', 'after', 'parent'):
            with self.subTest(field=field):
                edit_task(self.root, '02.01', changes={'aliases': []})
                edit_task(self.root, '01.02', changes={'aliases': ['ref']})
                def hook(_):
                    edit_task(self.root, '01.02', changes={'aliases': []})
                    edit_task(self.root, '02.01', changes={'aliases': ['ref']})
                changes = {'model_override': pair(), field: 'ref' if field == 'parent' else ['ref']}
                with self.assertRaisesRegex(TaskError, 'reference changed'):
                    edit_task(self.root, 'first', changes=changes, _model_validator=hook)
                self.assertEqual(self.current(), pair('old'))

    def test_gate_group_shorthand_keeps_its_meaning_with_fresh_graph_validation(self):
        add_task(self.root, 'G02.1', title='First gate')
        def hook(_):
            add_task(self.root, 'G02.2', title='New closing gate')
        result = edit_task(self.root, 'first', changes={'model_override': pair(), 'requires': ['G02']}, _model_validator=hook)
        self.assertEqual(result.tasks['01.01'].metadata['requires'], ['G02'])
        self.assertEqual(self.current(), pair())
        self.assertIn('G02.2', result.tasks)
        self.checked()

    def test_target_lifecycle_change_and_round_trip_invalidate_preflight(self):
        for action in ('done', 'reopen', 'remove_restore'):
            with self.subTest(action=action):
                def hook(_):
                    if action == 'remove_restore':
                        remove_tasks(self.root, ['first'])
                        restore_task(self.root, 'first', reason='Restore independently')
                    else:
                        done_task(self.root, 'first', message='Independent completion')
                        if action == 'reopen':
                            reopen_task(self.root, 'first', reason='Review independently')
                with self.assertRaisesRegex(TaskError, 'lifecycle changed'):
                    edit_task(self.root, 'first', changes={'model_override': pair()}, _model_validator=hook)
                self.assertEqual(self.current(), pair('old'))
                if Tracker(self.root).tasks['01.01'].done:
                    reopen_task(self.root, 'first', reason='Prepare next case')

    def test_config_and_policy_changes_invalidate_preflight_without_overwriting(self):
        for filename, contents in [('queuetie.toml', b'\n# changed config\n'),
                                   ('task-policy.json', b'{"schema": 1, "optional_groups": []}\n')]:
            with self.subTest(filename=filename):
                def hook(_):
                    p = self.root/filename
                    p.write_bytes(p.read_bytes()+contents if p.exists() else contents)
                with self.assertRaisesRegex(TaskError, 'configuration or policy changed'):
                    edit_task(self.root, 'first', changes={'model_override': pair()}, _model_validator=hook)
                self.assertEqual(self.current(), pair('old'))
        change_state(self.root, 'sync')

    def test_fresh_generation_graph_validation_runs_again_after_hook(self):
        def hook(_):
            edit_task(self.root, '01.02', changes={'requires': ['01.01']})
        with self.assertRaises(TaskError):
            edit_task(self.root, 'first', changes={'model_override': pair(), 'requires': ['01.02']}, _model_validator=hook)
        self.assertEqual(self.current(), pair('old'))
        self.assertEqual(Tracker(self.root).tasks['01.02'].metadata['requires'], ['01.01'])

    def test_preview_validates_without_lock_creation_and_rebases_independent_edits(self):
        (self.root/'.task-state.lock').unlink()
        before = self.files()
        hook = mock.Mock(return_value=None)
        preview = edit_task(self.root, 'first', changes={'model_override': pair()}, _model_validator=hook, dry_run=True).preview
        hook.assert_called_once()
        self.assertEqual(preview['fields']['01.01']['model_override']['after'], pair())
        self.assertEqual(before, self.files())
        self.assertFalse((self.root/'.task-state.lock').exists())

    def test_add_hook_rejection_does_not_reserve_candidate(self):
        before = self.files()
        with self.assertRaisesRegex(TaskError, 'rejected'):
            add_task(self.root, title='Candidate', model_override=pair(),
                     _model_validator=mock.Mock(side_effect=TaskError('rejected')))
        self.assertEqual(before, self.files())
        self.assertEqual(add_task(self.root, title='Next').added_task, '01.03')

    def test_auto_add_candidate_consumed_during_hook_is_explicit_conflict(self):
        def hook(proposal):
            self.assertEqual(proposal.requests[0].task, '01.03')
            add_task(self.root, title='Independent allocation')
        with self.assertRaises(TaskError) as error:
            add_task(self.root, title='Not silently renumbered', model_override=pair(), _model_validator=hook)
        self.assertEqual(error.exception.code, 'conflict')
        self.assertEqual(error.exception.details['candidate_id'], '01.03')
        self.assertNotIn('01.04', Tracker(self.root).tasks)
        self.assertIsNone(Tracker(self.root).tasks['01.03'].metadata.get('model_override'))

    def test_add_preserves_independent_edits_and_whole_request(self):
        def hook(_):
            edit_task(self.root, 'first', changes={'priority': 2})
        result = add_task(self.root, '03.01', title='Prepared', model_override=pair(), _model_validator=hook)
        self.assertEqual(result.tasks['03.01'].metadata['model_override'], pair())
        self.assertEqual(result.tasks['01.01'].metadata['priority'], 2)
        self.checked()

    def test_add_reference_alias_cannot_retarget_during_hook(self):
        def hook(_):
            edit_task(self.root, '01.01', changes={'aliases': []})
            edit_task(self.root, '01.02', changes={'aliases': ['first']})
        with self.assertRaisesRegex(TaskError, 'reference changed'):
            add_task(self.root, '03.01', title='Prepared', model_override=pair(), requires=['first'], _model_validator=hook)
        self.assertNotIn('03.01', Tracker(self.root).tasks)

    def test_captured_input_guards_alias_and_pair_but_permits_other_fields(self):
        captured = self.captured()
        edit_task(self.root, 'first', changes={'title': 'Preserved'})
        result = edit_task(self.root, 'first', _model_input=captured)
        self.assertEqual(result.tasks['01.01'].title, 'Preserved')
        self.assertEqual(self.current(), pair('proposed'))
        captured = self.captured()
        edit_task(self.root, 'first', changes={'model_override': pair('concurrent')})
        before = self.files()
        with self.assertRaisesRegex(TaskError, 'edited fields'):
            edit_task(self.root, 'first', _model_input=captured)
        self.assertEqual(before, self.files())

    def test_captured_input_cannot_be_reused_for_other_operation_or_target(self):
        captured = self.captured()
        before = self.files()
        with self.assertRaisesRegex(TaskError, 'different operation or target'):
            edit_task(self.root, '01.02', _model_input=captured)
        with self.assertRaisesRegex(TaskError, 'different operation or target'):
            add_task(self.root, '01.03', title='Different', _model_input=captured)
        self.assertEqual(before, self.files())

    def test_same_request_old_snapshot_stays_immutable_and_clear_is_guarded(self):
        original = Tracker(self.root)
        capture = capture_model_input(self.root, clear=True, edit_targets=('first',))
        edit_task(self.root, 'first', changes={'model_override': pair('concurrent')})
        with self.assertRaises(TaskError):
            edit_task(self.root, 'first', _model_input=capture)
        self.assertEqual(original.tasks['01.01'].metadata['model_override'], pair('old'))
        self.assertEqual(self.current(), pair('concurrent'))

    def test_batch_conflict_preserves_all_members_and_other_writer(self):
        def hook(_):
            edit_task(self.root, '01.02', changes={'model_override': pair('other')})
        with self.assertRaises(TaskError):
            edit_task(self.root, 'first', also=['01.02'], changes={'model_override': pair()}, _model_validator=hook)
        self.assertEqual(self.current(), pair('old'))
        self.assertEqual(Tracker(self.root).tasks['01.02'].metadata['model_override'], pair('other'))
        self.checked()

    def test_cooperating_process_can_write_while_validation_waits(self):
        for concurrent, outcome in [({'title': 'Concurrent independent'}, 'success'),
                                    ({'model_override': pair('concurrent')}, 'error')]:
            with self.subTest(concurrent=concurrent):
                edit_task(self.root, 'first', changes={'model_override': pair('old')})
                context = multiprocessing.get_context('spawn')
                parent, child = context.Pipe()
                process = context.Process(target=worker_edit, args=(self.root, child, {'model_override': pair()}), kwargs={'preflight': True})
                process.start();child.close()
                try:
                    self.assertTrue(parent.poll(20), 'preflight not reached')
                    self.assertEqual(parent.recv(), ('prepared', 'new'))
                    # Runs in a different process from the waiting hook. If the
                    # hook held a writer or reader lock this command would hang.
                    edit_task(self.root, 'first', changes=concurrent)
                    parent.send('release')
                    self.assertTrue(parent.poll(20), 'publication did not finish')
                    result = parent.recv()
                    self.assertEqual(result[0], outcome, result)
                    if outcome == 'error':
                        self.assertEqual(result[2], 'conflict')
                    else:
                        self.assertEqual(Tracker(self.root).tasks['01.01'].title, 'Concurrent independent')
                finally:
                    if process.is_alive():
                        process.join(20)
                    if process.is_alive():
                        process.terminate();process.join(5)
                    parent.close()
                self.assertEqual(process.exitcode, 0)
                self.checked()

    def test_external_editor_conflicts_before_each_independent_replace(self):
        import queuetie.operations as ops
        for after_tasks in (False, True):
            with self.subTest(after_tasks=after_tasks), tempfile.TemporaryDirectory() as directory:
                root = Path(directory);initialize(root);add_task(root, '01.01', title='Original', model_override=pair('old'))
                tracker = Tracker(root)
                external = tracker.catalogue_text.replace('Original', 'External editor')
                original_publish = ops._publish
                def publishing(updated, files, outputs, **options):
                    if not after_tasks:
                        tracker.config.tasks.write_bytes(external.encode())
                    return original_publish(updated, files, outputs, **options)
                def writing(path, text):
                    atomic_write(path, text)
                    if after_tasks and path == tracker.config.tasks:
                        tracker.config.tasks.write_bytes(text.replace('Original', 'External editor').encode())
                with mock.patch.object(ops, '_publish', side_effect=publishing), mock.patch.object(ops, 'atomic_write', side_effect=writing):
                    with self.assertRaisesRegex(TaskError, 'changed during publication'):
                        edit_task(root, '01.01', changes={'model_override': pair()})
                current = Tracker(root).tasks['01.01']
                self.assertEqual(current.title, 'External editor')
                self.assertEqual(current.metadata['model_override'], pair() if after_tasks else pair('old'))
                change_state(root, 'sync');check_project(Tracker(root), generated=True)

    def test_faults_before_after_each_changed_edit_file_exact_retry_and_sync(self):
        for recover in ('retry', 'sync'):
            for step in (1, 2, 3):
                for after in (False, True):
                    with self.subTest(recover=recover, step=step, after=after), tempfile.TemporaryDirectory() as directory:
                        root = Path(directory);initialize(root)
                        config = root/'queuetie.toml'
                        config.write_bytes(config.read_bytes()+b'\n[views]\npending = "Roadmap.md"\n')
                        add_task(root, '01.01', title='A', model_override=pair('old'))
                        add_task(root, '01.02', title='B')
                        tasks = root/'TASKS.md';tasks.write_bytes(tasks.read_bytes().replace(b'\n', b'\r\n'));tasks.chmod(0o640)
                        change_state(root, 'sync')
                        original = Tracker(root);untouched = (root/'DONE.md').read_bytes(), (root/'task-state.json').read_bytes()
                        count = 0
                        def writing(path, text):
                            nonlocal count
                            count += 1
                            if count == step and not after:
                                raise OSError('injected publication stop')
                            atomic_write(path, text)
                            if count == step and after:
                                raise OSError('injected publication stop')
                        proposed = pair('  café\r\n-->\t ')
                        with mock.patch('queuetie.operations.atomic_write', side_effect=writing):
                            with self.assertRaisesRegex(OSError, 'publication stop'):
                                edit_task(root, '01.01', also=['01.02'], changes={'model_override': proposed})
                        self.assertEqual(count, step)
                        canonical_published = step > 1 or after
                        current = Tracker(root)
                        self.assertEqual([current.tasks[i].metadata.get('model_override') for i in ('01.01', '01.02')],
                                         [proposed, proposed] if canonical_published else [pair('old'), None])
                        if recover == 'retry':
                            edit_task(root, '01.01', also=['01.02'], changes={'model_override': proposed})
                        else:
                            change_state(root, 'sync')
                        self.assertEqual(stat.S_IMODE(tasks.stat().st_mode), 0o640)
                        self.assertNotIn(b'\n', tasks.read_bytes().replace(b'\r\n', b''))
                        self.assertEqual(untouched, ((root/'DONE.md').read_bytes(), (root/'task-state.json').read_bytes()))
                        check_project(Tracker(root), generated=True, strict_evidence=True)
                        before = {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in root.iterdir() if p.is_file()}
                        change_state(root, 'sync')
                        self.assertEqual(before, {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in root.iterdir() if p.is_file()})

    def test_equivalent_json_spelling_does_not_fabricate_same_field_conflict(self):
        edit_task(self.root, 'first', changes={'model_override': pair('café')})
        def hook(_):
            path = self.root/'TASKS.md'
            path.write_bytes(path.read_bytes().replace(b'caf\\u00e9', 'café'.encode()))
        edit_task(self.root, 'first', changes={'model_override': pair('café')}, _model_validator=hook)
        self.assertIn('café'.encode(), (self.root/'TASKS.md').read_bytes())
        self.assertEqual(self.current(), pair('café'))
        self.checked()

    def test_model_spec_content_is_not_reread_after_hook(self):
        path = self.root/'model.txt';path.write_bytes(b'captured\r\n')
        captured = capture_model_input(self.root, provider='example', spec_file=path, edit_targets=('first',))
        def hook(_):
            path.write_bytes(b'changed external content')
        edit_task(self.root, 'first', _model_input=captured, _model_validator=hook)
        self.assertEqual(self.current(), pair('captured\r\n'))

    def test_binding_change_after_hook_is_checked_again_before_publication(self):
        path = self.root/'model.txt';path.write_bytes(b'captured')
        captured = capture_model_input(self.root, provider='example', spec_file=path, edit_targets=('first',))
        def hook(_):
            path.unlink();path.symlink_to(self.root/'TASKS.md')
        with self.assertRaisesRegex(TaskError, 'separate'):
            edit_task(self.root, 'first', _model_input=captured, _model_validator=hook)
        self.assertEqual(self.current(), pair('old'))

    def test_invalid_add_graph_rejects_before_hook_and_valid_preview_is_read_only(self):
        hook = mock.Mock(return_value=None)
        before = self.files()
        with self.assertRaises(TaskError):
            add_task(self.root, '01.03', title='Bad', requires=['01.03'], model_override=pair(), _model_validator=hook)
        hook.assert_not_called()
        result = add_task(self.root, '01.03', title='Good', model_override=pair(), _model_validator=hook, dry_run=True)
        hook.assert_called_once()
        self.assertEqual(result.preview['candidate_id'], '01.03')
        self.assertEqual(before, self.files())

    def test_add_publication_faults_preserve_pair_and_do_not_duplicate_retries(self):
        for step in (1, 2):
            for after in (False, True):
                with self.subTest(step=step, after=after), tempfile.TemporaryDirectory() as directory:
                    root = Path(directory);initialize(root)
                    count = 0
                    def writing(path, text):
                        nonlocal count
                        count += 1
                        if count == step and not after:
                            raise OSError('injected add stop')
                        atomic_write(path, text)
                        if count == step and after:
                            raise OSError('injected add stop')
                    hook = mock.Mock(return_value=None)
                    with mock.patch('queuetie.operations.atomic_write', side_effect=writing):
                        with self.assertRaisesRegex(OSError, 'add stop') as error:
                            add_task(root, title='Candidate', model_override=pair(' exact\r\n '), _model_validator=hook)
                    self.assertEqual(error.exception.details['candidate_id'], '01.01')
                    hook.assert_called_once()
                    if step == 1 and not after:
                        add_task(root, '01.01', title='Candidate', model_override=pair(' exact\r\n '), _model_validator=hook)
                    else:
                        # Explicit retries cannot duplicate an already-published
                        # add. Sync repairs views, not by allocating another ID.
                        with self.assertRaises(TaskError):
                            add_task(root, '01.01', title='Candidate', model_override=pair(' exact\r\n '))
                        change_state(root, 'sync')
                    current = Tracker(root)
                    self.assertEqual(list(current.tasks), ['01.01'])
                    self.assertEqual(current.tasks['01.01'].metadata['model_override'], pair(' exact\r\n '))
                    check_project(current, generated=True, strict_evidence=True)

    def test_editor_revision_still_rejects_same_target_changes_and_alias_retarget(self):
        from queuetie.authoring import EditorRevision, _signature
        captured = Tracker(self.root)
        revision = EditorRevision(captured.root, 'edit', 'first', False, captured.config.raw,
                                  captured.policy_bytes, _signature(captured, 'first', False))
        edit_task(self.root, '01.02', changes={'title': 'Unrelated safe edit'})
        edit_task(self.root, 'first', changes={'description': 'Reviewed prose', 'model_override': pair()},
                  expected_revision=revision, _model_validator=lambda _: None)
        captured = Tracker(self.root)
        revision = EditorRevision(captured.root, 'edit', 'first', False, captured.config.raw,
                                  captured.policy_bytes, _signature(captured, 'first', False))
        def hook(_):
            edit_task(self.root, '01.01', changes={'aliases': []})
            edit_task(self.root, '01.02', changes={'aliases': ['first']})
        with self.assertRaises(TaskError):
            edit_task(self.root, 'first', changes={'description': 'Stale prose', 'model_override': pair('stale')},
                      expected_revision=revision, _model_validator=hook)
        self.assertEqual(Tracker(self.root).tasks['01.01'].description, 'Reviewed prose')
        self.assertIsNone(Tracker(self.root).tasks['01.02'].metadata.get('model_override'))

    def test_whole_pair_input_capture_pins_all_explicit_fields_and_references(self):
        edit_task(self.root, '01.02', changes={'aliases': ['dependency']})
        captured = self.captured(edit_fields=('title',), references=('dependency',))
        edit_task(self.root, '01.01', changes={'title': 'Other author'})
        with self.assertRaisesRegex(TaskError, 'edited fields'):
            edit_task(self.root, 'first', changes={'title': 'Mine'}, _model_input=captured)
        self.assertEqual(self.current(), pair('old'))
        captured = self.captured(references=('dependency',))
        edit_task(self.root, '01.02', changes={'aliases': []})
        with self.assertRaisesRegex(TaskError, 'reference changed'):
            edit_task(self.root, 'first', changes={'requires': ['dependency']}, _model_input=captured)
        self.assertEqual(self.current(), pair('old'))
