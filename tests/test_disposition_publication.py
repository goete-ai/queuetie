"""24.03: real durable planning publication, exact retries and source freshness.

These tests interrupt the production atomic writer, inspect real generations,
and recover through the same internal API or the existing sync command.  The
contract oracle is deliberately not involved in publication/recovery evidence.
"""
from __future__ import annotations

from copy import deepcopy
import hashlib
import json
import multiprocessing
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
from unittest import mock

from queuetie.catalogue import read_tasks
from queuetie.disposition_operations import DispositionRevision, transition_tasks
from queuetie.errors import TaskError
from queuetie.lifecycle import reopen_task
from queuetie.notes import note_task
from queuetie.operations import add_task, change_state, done_task, edit_task, initialize
from queuetie.removal import remove_tasks
from queuetie.sequence_ops import change_sequence
from queuetie.state_storage import decode_state
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker
from queuetie.validation import check_project
from disposition_storage_support import PAIR, PATHS, forbid_providers, managed
from test_product import ProductCase
from path_fixtures import located, within


KEY = 'planning.24.03:publication-1'
REASON = 'Reconsider café\r\nKeep every earlier observation.'
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


def digest(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def resign(receipt):
    """An attacker can recalculate hashes; semantic authorization must still win."""
    value = {key: item for key, item in receipt.items() if key != 'intent_sha256'}
    receipt['intent_sha256'] = digest(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                               separators=(',', ':')))


def edited(text, edits):
    for edit in reversed(edits):
        start = edit['start']
        assert text[start:start + len(edit['before'])] == edit['before']
        text = text[:start] + edit['after'] + text[start + len(edit['before']):]
    return text


def reviewed_worker(root, connection):
    """A pipe barrier keeps real reviewed state stale without timing assumptions."""
    try:
        revision = DispositionRevision.capture(Tracker(root), ['first'], 'unplanned', reason=REASON)
        connection.send(('reviewed', revision.signature))
        assert connection.poll(20), 'parent did not release reviewed planning request'
        assert connection.recv() == 'release'
        updated, report = transition_tasks(root, ['first'], 'unplanned', reason=REASON,
                                           expected_revision=revision)
        connection.send(('success', updated.tasks['01.01'].disposition, report['operation_id']))
    except BaseException as error:
        connection.send(('error', type(error).__name__, getattr(error, 'code', None), str(error)))
    finally:
        connection.close()


class DispositionPublicationTests(ProductCase):
    def create(self, root=None, *, effects=False, custom=False, crlf=False):
        root = root or self.root
        initialize(root, paths=PATHS if custom else None)
        add_task(root, '01.01', title='Retained café', aliases=['first'],
                 description='Exact description.  \n\nSecond line.', model_override=deepcopy(PAIR))
        add_task(root, '01.02', title='Second')
        add_task(root, '01.03', title='Third')
        add_task(root, '02.01', title='Independent')
        if effects:
            change_sequence(root, 'add', 'delivery', title='Delivery',
                            items=['01.01', '01.02', '01.03'])
            note_task(root, 'first', message='Observed before completion.')
            done_task(root, 'first', message='Actual successful completion, retained forever.')
            change_state(root, 'select', ident='01.02')
            change_state(root, 'defer', ident='01.03', reason='Explicit current hold', indefinite=True)
            note_task(root, '01.03', message='Hold investigation observation.')
        tracker = Tracker(root)
        if crlf:
            atomic_write(tracker.config.tasks, tracker.catalogue_text.replace('\n', '\r\n'))
        tracker.config.tasks.chmod(0o640)
        tracker.config.done.chmod(0o600)
        change_state(root, 'sync')
        return Tracker(root)

    def request(self, root=None, *, effects=False, **kwargs):
        options = dict(reason=REASON, request_id=KEY)
        if effects:
            options['actions'] = dict(clear_selection=['01.02'], cancel_deferrals=['01.03'],
                                      detach=['01.01', '01.02', '01.03'], reopen=['01.01'])
        options.update(kwargs)
        targets = ['01.03', 'first', '01.02'] if effects else ['first']
        return transition_tasks(root or self.root, targets, 'unplanned', **options)

    def interrupt(self, root=None, *, step=2, after=False, effects=False, **kwargs):
        paths = []
        def writer(path, text):
            paths.append(path)
            if len(paths) == step and not after:
                raise OSError('injected planning publication boundary')
            atomic_write(path, text)
            if len(paths) == step and after:
                raise OSError('injected planning publication boundary')
        with mock.patch('queuetie.operations.atomic_write', side_effect=writer):
            with self.assertRaisesRegex(OSError, 'planning publication boundary'):
                self.request(root, effects=effects, **kwargs)
        self.assertEqual(len(paths), step)
        return paths

    def assert_conflict_without_writes(self, call, root=None, *, codes=None):
        root = root or self.root
        before = managed(root)
        with self.assertRaises(TaskError) as error:
            call()
        if codes is not None:
            self.assertIn(error.exception.code, codes)
        self.assertEqual(managed(root), before)
        return error.exception

    def test_before_and_after_every_boundary_exact_retry_and_sync(self):
        for recovery in ('retry', 'sync'):
            for step in range(1, 5):
                for after in (False, True):
                    with self.subTest(recovery=recovery, step=step, after=after), \
                            tempfile.TemporaryDirectory(prefix='qt planning boundary ') as folder:
                        root = Path(folder)
                        original = self.create(root, effects=True, custom=True, crlf=True)
                        before = managed(root)
                        ledger = deepcopy(original.state['completions'])
                        notes = deepcopy(original.state['notes'])
                        paths = self.interrupt(root, effects=True, step=step, after=after)
                        expected_order = [original.config.state, original.config.tasks,
                                          original.config.state, original.config.todo]
                        self.assertEqual(paths, expected_order[:step])
                        self.assertNotIn(original.config.done, paths)
                        state = decode_state(original.config.state.read_bytes(), 'task state')
                        pending = state.get('pending_planning')
                        event = pending['event'] if pending else next(
                            iter(state.get('planning_events', ())), None)
                        if pending is not None:
                            self.assert_conflict_without_writes(lambda: Tracker(root), root)
                        # A batch has only two possible catalogue generations.
                        raw = read_tasks(original.config.tasks)
                        published = step > 2 or (step == 2 and after)
                        self.assertEqual([raw[i].disposition for i in ('01.01', '01.02', '01.03')],
                                         ['unplanned' if published else 'planned'] * 3)
                        self.assertEqual(raw['01.01'].done, not published)
                        if recovery == 'sync':
                            change_state(root, 'sync')
                            if step == 1 and not after:
                                self.assertEqual(Tracker(root).tasks['01.01'].disposition, 'planned')
                                self.request(root, effects=True)
                        else:
                            replay_before = managed(root)
                            self.request(root, effects=True)
                            if pending is None and event is not None:
                                # Committed keyed replay is read-only, including
                                # after an interrupted final derived-view write.
                                self.assertEqual(managed(root), replay_before)
                                change_state(root, 'sync')
                        final = Tracker(root)
                        self.assertGreaterEqual(final.state['schema'], 8)  # 11 with scope history (38.02)
                        self.assertIsNone(final.state['pending_planning'])
                        self.assertEqual(len(final.state['planning_events']), 1)
                        decision = final.state['planning_events'][0]
                        self.assertEqual(decision['targets'], ['01.03', '01.01', '01.02'])
                        if event is not None:
                            self.assertEqual(decision, event)
                        self.assertFalse(decision['completion_evidence'])
                        self.assertTrue(all(final.tasks[i].disposition == 'unplanned' and
                                            not final.tasks[i].done for i in decision['targets']))
                        self.assertEqual(final.sequences['delivery'].items, ())
                        self.assertIsNone(final.state['current'])
                        self.assertNotIn('01.03', final.state['deferrals'])
                        self.assertEqual(final.state['notes'], notes)
                        self.assertEqual(final.state['completions'], ledger)
                        self.assertEqual(final.state['selections'], original.state['selections'])
                        retained_holds = original.state['deferral_events']
                        self.assertEqual(final.state['deferral_events'][:len(retained_holds)], retained_holds)
                        self.assertEqual(final.state['deferral_events'][-1]['operation'], 'undefer')
                        self.assertEqual(final.tasks['01.01'].model_override, PAIR)
                        self.assertEqual(final.tasks['02.01'].body, original.tasks['02.01'].body)
                        self.assertEqual(managed(root)[str(final.config.done.relative_to(final.config.root))],
                                         before[str(original.config.done.relative_to(original.config.root))])
                        self.assertEqual(stat.S_IMODE(final.config.tasks.stat().st_mode), 0o640)
                        self.assertNotIn(b'\n', final.config.tasks.read_bytes().replace(b'\r\n', b''))
                        check_project(final, generated=True, strict_evidence=True)
                        settled = managed(root)
                        change_state(root, 'sync')
                        self.assertEqual(managed(root), settled)

    def test_pending_intent_blocks_readers_previews_and_unrelated_writers(self):
        self.create()
        self.interrupt()
        calls = [lambda: Tracker(self.root),
                 lambda: self.request(dry_run=True),
                 lambda: transition_tasks(self.root, ['01.02'], 'unplanned', reason=REASON),
                 lambda: self.request(reason='A different decision'),
                 lambda: self.request(request_id='different-request'),
                 lambda: self.request(actions={'clear_selection': ['01.02']}),
                 lambda: edit_task(self.root, '01.02', changes={'title': 'Unauthorized'}),
                 lambda: add_task(self.root, '03.01', title='Unrelated new task'),
                 lambda: note_task(self.root, '01.02', message='Unrelated observation.'),
                 lambda: done_task(self.root, '01.02', message='Unrelated result.'),
                 lambda: remove_tasks(self.root, ['01.02']),
                 lambda: remove_tasks(self.root, ['01.02'], dry_run=True),
                 lambda: change_state(self.root, 'select', clear=True)]
        for call in calls:
            self.assert_conflict_without_writes(call)
        for args in (('status',), ('status', 'first', '--history'), ('plan',), ('check', '--generated')):
            before = managed(self.root)
            result = self.cli(*args, expected=2)
            self.assertIn('planning', result.stderr.lower())
            self.assertEqual(managed(self.root), before)
        recovered, report = self.request()
        self.assertTrue(report['recovered'])
        self.assertEqual(recovered.tasks['01.01'].disposition, 'unplanned')
        check_project(recovered, generated=True)

    def test_sync_refuses_every_changed_managed_input_without_overwriting(self):
        for key in ('tasks', 'done', 'todo', 'config', 'policy', 'state'):
            with self.subTest(key=key), tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                original = self.create(root)
                self.interrupt(root)
                config = original.config
                path = config.config_file if key == 'config' else getattr(config, key)
                if key == 'state':
                    state = decode_state(path.read_bytes(), 'task state')
                    state['current'] = dict(task='01.02', reason='Other selection', at_commit=None)
                    atomic_write(path, json.dumps(state) + '\n')
                elif key == 'policy':
                    atomic_write(path, '{"schema":1,"optional_groups":["90"]}\n')
                else:
                    path.write_bytes(path.read_bytes() + b'\n# External edit: retain this.\n')
                self.assert_conflict_without_writes(lambda: change_state(root, 'sync'), root)
                self.assert_conflict_without_writes(lambda: self.request(root), root)

    def test_external_editor_after_validation_is_detected_before_intent_publication(self):
        import queuetie.disposition_operations as publication
        original = self.create()
        original_publish = publication._publish
        expected = None
        def publisher(updated, files, outputs):
            nonlocal expected
            original.config.tasks.write_bytes(original.config.tasks.read_bytes().replace(
                b'Independent', b'Concurrent external author retained'))
            expected = managed(self.root)
            return original_publish(updated, files, outputs)
        with mock.patch.object(publication, '_publish', side_effect=publisher):
            with self.assertRaises(TaskError) as error:
                self.request()
        self.assertEqual(error.exception.code, 'conflict')
        self.assertEqual(managed(self.root), expected)
        state = decode_state(original.config.state.read_bytes(), 'task state')
        self.assertIsNone(state.get('pending_planning'))
        self.assertFalse(state.get('planning_events'))
        tracker = Tracker(self.root)
        self.assertEqual(tracker.tasks['01.01'].disposition, 'planned')
        self.assertEqual(tracker.tasks['02.01'].title, 'Concurrent external author retained')

    def test_recomputed_receipt_hashes_cannot_authorize_arbitrary_catalogue_edits(self):
        self.create()
        self.interrupt()
        path = self.root / 'task-state.json'
        original = decode_state(path.read_bytes(), 'task state')
        source = (self.root / 'TASKS.md').read_bytes().decode('utf-8')
        for alteration in ('unrelated-title', 'unrelated-checkbox', 'different-disposition'):
            with self.subTest(alteration=alteration):
                state = deepcopy(original)
                receipt = state['pending_planning']
                edits = receipt['edits']
                if alteration == 'unrelated-title':
                    edits.append(dict(start=source.index('Independent'), before='Independent',
                                      after='Arbitrary replacement beyond the approved proposal'))
                elif alteration == 'unrelated-checkbox':
                    offset = source.index('- [ ] **02.01') + len('- [')
                    edits.append(dict(start=offset, before=' ', after='x'))
                else:
                    candidate = next(edit for edit in edits if 'unplanned' in edit['after'])
                    candidate['after'] = candidate['after'].replace('unplanned', 'rejected')
                edits.sort(key=lambda edit: edit['start'])
                receipt['after_tasks'] = digest(edited(source, edits))
                resign(receipt)
                atomic_write(path, json.dumps(state) + '\n')
                self.assert_conflict_without_writes(lambda: change_state(self.root, 'sync'))
                self.assert_conflict_without_writes(lambda: self.request())
        atomic_write(path, json.dumps(original) + '\n')
        change_state(self.root, 'sync')
        self.assertEqual(Tracker(self.root).tasks['02.01'].title, 'Independent')
        self.assertFalse(Tracker(self.root).tasks['02.01'].done)
        check_project(Tracker(self.root), generated=True, strict_evidence=True)

    def test_recomputed_receipt_hash_does_not_bless_missing_named_action(self):
        self.create(effects=True)
        self.interrupt(effects=True)
        path = self.root / 'task-state.json'
        state = decode_state(path.read_bytes(), 'task state')
        receipt = state['pending_planning']
        receipt['request']['actions']['clear_selection'] = []
        resign(receipt)
        atomic_write(path, json.dumps(state) + '\n')
        self.assert_conflict_without_writes(lambda: change_state(self.root, 'sync'))

    def test_recovery_can_itself_be_interrupted_without_duplicating_decision(self):
        self.create(effects=True)
        self.interrupt(effects=True)
        pending = decode_state((self.root / 'task-state.json').read_bytes(), 'task state')['pending_planning']
        done = (self.root / 'DONE.md').read_bytes()
        def writer(path, text):
            atomic_write(path, text)
            if path.name == 'TASKS.md':
                raise OSError('interrupted recovery after catalogue replace')
        with mock.patch('queuetie.operations.atomic_write', side_effect=writer):
            with self.assertRaisesRegex(OSError, 'interrupted recovery'):
                change_state(self.root, 'sync')
        change_state(self.root, 'sync')
        tracker = Tracker(self.root)
        self.assertEqual(tracker.state['planning_events'], [pending['event']])
        self.assertEqual((self.root / 'DONE.md').read_bytes(), done)
        check_project(tracker, generated=True, strict_evidence=True)

    def test_directory_fsync_failure_after_intent_replace_is_recoverable(self):
        self.create()
        real_fsync = os.fsync
        failed = False
        def fsync(fd):
            nonlocal failed
            if stat.S_ISDIR(os.fstat(fd).st_mode) and not failed:
                failed = True
                raise OSError('planning directory durability boundary')
            return real_fsync(fd)
        with mock.patch('queuetie.storage.os.fsync', side_effect=fsync):
            with self.assertRaisesRegex(OSError, 'directory durability'):
                self.request()
        self.assertTrue(failed)
        self.assert_conflict_without_writes(lambda: Tracker(self.root))
        change_state(self.root, 'sync')
        tracker = Tracker(self.root)
        self.assertEqual(len(tracker.state['planning_events']), 1)
        check_project(tracker, generated=True)

    def test_preview_and_true_noop_preserve_every_byte_mtime_and_absent_lock(self):
        original = self.create()
        lock = self.root / '.task-state.lock'
        lock.unlink()
        before = managed(self.root)
        with forbid_providers():
            _, preview = self.request(dry_run=True)
        self.assertTrue(preview['can_apply'])
        self.assertIsNone(preview.get('operation_id'))
        self.assertEqual(managed(self.root), before)
        self.assertFalse(lock.exists())
        # A no-op does not repair an independently stale generated view.
        original.config.todo.write_bytes(b'Stale view deliberately preserved by no-op.\n')
        before = managed(self.root)
        _, report = transition_tasks(self.root, ['first', '01.02'], 'planned')
        self.assertFalse(report['changed'])
        self.assertEqual(managed(self.root), before)
        self.assertFalse(lock.exists())
        self.assertEqual(decode_state(original.config.state.read_bytes(), 'task state')['schema'], original.state['schema'])

    def test_exact_keyed_retry_retains_identity_across_independent_notes_and_prose(self):
        self.create()
        _, applied = self.request()
        event = deepcopy(applied['event'])
        edit_task(self.root, '02.01', changes={'title': 'Other author retained'})
        edit_task(self.root, 'first', changes={'description': 'Independent clarification of retained work.'})
        note_task(self.root, 'first', message='A later observation, not a planning decision.')
        before = managed(self.root)
        _, retried = self.request(reason='  ' + REASON + '\u2003')
        self.assertTrue(retried['already_applied'])
        self.assertEqual(retried['operation_id'], applied['operation_id'])
        self.assertEqual(retried['event'], event)
        self.assertEqual(managed(self.root), before)
        self.assertEqual(len(Tracker(self.root).state['planning_events']), 1)

    def test_keyed_retry_conflicts_with_changed_content_order_and_reserved_note_keys(self):
        self.create()
        transition_tasks(self.root, ['first', '01.02'], 'unplanned', reason=REASON, request_id=KEY)
        calls = [lambda: transition_tasks(self.root, ['01.02', 'first'], 'unplanned', reason=REASON, request_id=KEY),
                 lambda: transition_tasks(self.root, ['first'], 'unplanned', reason=REASON, request_id=KEY),
                 lambda: transition_tasks(self.root, ['first', '01.02'], 'unplanned', reason='Changed', request_id=KEY),
                 lambda: note_task(self.root, '01.03', message='Key must remain reserved.', request_id=KEY)]
        for call in calls:
            self.assert_conflict_without_writes(call, codes={'conflict'})
        note_task(self.root, '01.03', message='Separate reservation.', request_id='existing-note')
        self.assert_conflict_without_writes(lambda: transition_tasks(
            self.root, ['01.03'], 'unplanned', reason=REASON, request_id='existing-note'), codes={'conflict'})

    def test_keyed_retry_cannot_cross_later_decision_even_when_state_returns(self):
        self.create()
        self.request()
        transition_tasks(self.root, ['first'], 'rejected', reason='Do not implement this proposal.')
        transition_tasks(self.root, ['first'], 'unplanned', reason=REASON)
        self.assert_conflict_without_writes(lambda: self.request(), codes={'conflict'})

    def test_keyed_reentry_retry_cannot_cross_completion_and_reopening(self):
        self.create()
        self.request()
        options = dict(reason='Fresh commitment.', placement={'first': 'group-only'}, request_id='reentry')
        transition_tasks(self.root, ['first'], 'planned', **options)
        done_task(self.root, 'first', message='Later actual completion.')
        # A same-state unkeyed call is still a no-op on completed work.
        before = managed(self.root)
        _, report = transition_tasks(self.root, ['first'], 'planned')
        self.assertFalse(report['changed'])
        self.assertEqual(managed(self.root), before)
        reopen_task(self.root, 'first', reason='Start another execution cycle.')
        self.assert_conflict_without_writes(lambda: transition_tasks(
            self.root, ['first'], 'planned', **options), codes={'conflict'})

    def test_keyed_retry_refuses_changed_addressed_selection_hold_or_membership(self):
        for effect in ('selection', 'hold', 'membership'):
            with self.subTest(effect=effect), tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                self.create(root)
                self.request(root)
                options = dict(reason='Fresh commitment.', placement={'first': 'group-only'}, request_id='reentry')
                transition_tasks(root, ['first'], 'planned', **options)
                if effect == 'selection':
                    change_state(root, 'select', ident='first')
                elif effect == 'hold':
                    change_state(root, 'defer', ident='first', reason='New hold.', indefinite=True)
                else:
                    change_sequence(root, 'add', 'later', title='Later membership', items=['01.01'])
                self.assert_conflict_without_writes(lambda: transition_tasks(
                    root, ['first'], 'planned', **options), root, codes={'conflict'})

    def test_unkeyed_cleanup_retry_is_not_an_implicit_repair_command(self):
        self.create(effects=True)
        self.request(effects=True, request_id=None)
        self.assert_conflict_without_writes(lambda: self.request(effects=True, request_id=None))
        before = managed(self.root)
        _, report = transition_tasks(self.root, ['first', '01.02', '01.03'], 'unplanned', reason=REASON)
        self.assertFalse(report['changed'])
        self.assertEqual(managed(self.root), before)

    def test_revision_permits_independent_edits_without_losing_them(self):
        self.create()
        revision = DispositionRevision.capture(Tracker(self.root), ['first'], 'unplanned', reason=REASON)
        edit_task(self.root, '02.01', changes={'title': 'Recaptured independent title'})
        note_task(self.root, '01.02', message='Independent state event.')
        updated, _ = transition_tasks(self.root, ['first'], 'unplanned', reason=REASON,
                                      expected_revision=revision)
        self.assertEqual(updated.tasks['02.01'].title, 'Recaptured independent title')
        self.assertEqual(updated.state['notes'][-1]['message'], 'Independent state event.\n')
        check_project(updated, generated=True)

    def test_revision_refuses_changed_target_definition_and_alias_retargeting(self):
        for change in ('definition', 'alias', 'dependency', 'selection', 'hold', 'policy'):
            with self.subTest(change=change), tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                self.create(root)
                revision = DispositionRevision.capture(Tracker(root), ['first'], 'unplanned', reason=REASON)
                if change == 'definition':
                    edit_task(root, 'first', changes={'title': 'New addressed source'})
                elif change == 'alias':
                    edit_task(root, '01.01', changes={'aliases': []})
                    edit_task(root, '01.02', changes={'aliases': ['first']})
                elif change == 'dependency':
                    edit_task(root, '01.02', changes={'requires': ['01.01']})
                elif change == 'selection':
                    change_state(root, 'select', ident='first')
                elif change == 'hold':
                    change_state(root, 'defer', ident='first', reason='New captured hold.', indefinite=True)
                else:
                    atomic_write(root / 'task-policy.json', '{"schema":1,"optional_groups":["90"]}\n')
                self.assert_conflict_without_writes(lambda: transition_tasks(
                    root, ['first'], 'unplanned', reason=REASON, expected_revision=revision), root,
                    codes={'conflict', 'unmet_prerequisites'})

    def test_cooperating_writer_can_progress_during_review_and_stale_target_is_refused(self):
        for ident, outcome in (('02.01', 'success'), ('01.01', 'error')):
            with self.subTest(edited=ident), tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                self.create(root)
                context = multiprocessing.get_context('spawn')
                parent, child = context.Pipe()
                process = context.Process(target=reviewed_worker, args=(root, child))
                process.start()
                child.close()
                try:
                    self.assertTrue(parent.poll(20), 'planning review did not reach its barrier')
                    self.assertEqual(parent.recv()[0], 'reviewed')
                    # The child retains its reviewed token while a separate
                    # cooperating process completes this ordinary source edit.
                    edit_task(root, ident, changes={'title': 'Concurrent author retained'})
                    parent.send('release')
                    self.assertTrue(parent.poll(20), 'planning publisher did not finish')
                    result = parent.recv()
                    self.assertEqual(result[0], outcome, result)
                    if outcome == 'error':
                        self.assertEqual(result[2], 'conflict')
                        self.assertEqual(Tracker(root).tasks['01.01'].disposition, 'planned')
                    else:
                        self.assertEqual(result[1], 'unplanned')
                    self.assertEqual(Tracker(root).tasks[ident].title, 'Concurrent author retained')
                finally:
                    process.join(20)
                    if process.is_alive():
                        process.terminate()
                        process.join(5)
                    parent.close()
                self.assertEqual(process.exitcode, 0)
                check_project(Tracker(root), generated=True, strict_evidence=True)

    def test_detached_reports_cannot_mutate_retained_decision_or_tracker(self):
        self.create()
        tracker, report = self.request()
        recorded = deepcopy(tracker.state['planning_events'])
        report['event']['reason'] = 'Mutated caller result'
        report['event']['targets'].append('02.01')
        self.assertEqual(tracker.state['planning_events'], recorded)
        self.assertEqual(Tracker(self.root).state['planning_events'], recorded)


class DispositionTransitionIntegrationTests(ProductCase):
    def test_source_python_api_workflow(self):
        from disposition_transition_scenario import run_scenario
        from test_product import ROOT
        report = run_scenario(sys.executable, self.root / 'source acceptance',
                              env=dict(os.environ, PYTHONPATH=str(ROOT / 'src')))
        self.assertTrue(report['passed'])
        self.assertIn(str(ROOT / 'src'), report['api_origin'])

    def test_fresh_wrapper_interpreter_workflow(self):
        from disposition_transition_scenario import run_scenario
        from test_product import ROOT
        sys.path.insert(0, str(ROOT / 'scripts'))
        from release_support import FIRST_LAUNCH_TIMEOUT, clean_environment, copy_sources
        source = self.root / 'source with spaces'
        copy_sources(ROOT, source)
        env = clean_environment(python=sys.executable)
        bootstrap = subprocess.run([str(source / 'queuetie'), '--version'], cwd=self.root,
                                   env=env, text=True, capture_output=True, timeout=FIRST_LAUNCH_TIMEOUT)
        self.assertEqual(bootstrap.returncode, 0, bootstrap.stdout + bootstrap.stderr)
        python = source / '.venv/bin/python'
        # bootstrap.py runs checkout sources via PYTHONPATH; it deliberately
        # does not install the project into the interpreter's site-packages.
        report = run_scenario(python, self.root / 'wrapper acceptance',
                              env=dict(env, PYTHONPATH=str(source / 'src')))
        self.assertTrue(report['passed'])
        self.assertEqual(report['interpreter'], located(python))
        self.assertTrue(within(report['api_origin'], source / 'src'), report['api_origin'])
        self.assertTrue(report['no_providers'])
        marker = source / '.venv/.queuetie-bootstrap.json'
        before = (marker.read_bytes(), marker.stat().st_mtime_ns)
        reused = subprocess.run([str(source / 'queuetie'), '--version'], cwd=self.root,
                                env=env, text=True, capture_output=True, timeout=90)
        self.assertEqual(reused.returncode, 0, reused.stdout + reused.stderr)
        self.assertEqual((marker.read_bytes(), marker.stat().st_mtime_ns), before)
