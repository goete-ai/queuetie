"""24.06: cooperating readers at real planning-publication boundaries.

The existing planning failure matrix proves recovery at individual file writes.
These tests add the distinct process guarantee: a reader that attempts the shared
snapshot lock while a planning writer is paused cannot inspect its intermediate
generation. An interrupted writer leaves either a pending intent or a committed
decision with a stale derived view; neither outcome promises multi-file rollback.
"""
from __future__ import annotations

from copy import deepcopy
import errno
import fcntl
import multiprocessing
import os
from pathlib import Path
from unittest import mock

from queuetie.catalogue import read_tasks
from queuetie.disposition_operations import transition_tasks
from queuetie.errors import TaskError
from queuetie.operations import add_task, change_state, done_task, initialize
from queuetie.sequence_ops import change_sequence
from queuetie.state_storage import decode_state
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker
from queuetie.validation import check_project
from disposition_storage_support import PAIR, forbid_providers, managed
from test_product import ProductCase


TARGETS = ('01.01', '01.02', '01.03')
REQUEST_ID = 'foundation.reader-barrier'
REASON = 'Withdraw the delivery commitment; retain the earlier successful cycle.'
PUBLICATION_PATHS = ('task-state.json', 'TASKS.md', 'task-state.json', 'TODO.md')


def _request(root):
    return transition_tasks(
        root, list(TARGETS), 'unplanned', reason=REASON, request_id=REQUEST_ID,
        actions={'clear_selection': ['01.02'], 'cancel_deferrals': ['01.03'],
                 'detach': list(TARGETS), 'reopen': ['01.01']})


def _paused_planning_writer(root, connection, stage, interrupt):
    """Report after a real replacement, then hold the existing writer lock."""
    paths = []
    try:
        def writer(path, text):
            atomic_write(path, text)
            paths.append(path.name)
            if len(paths) == stage:
                connection.send(('paused', tuple(paths)))
                assert connection.poll(20), 'parent did not release planning writer'
                assert connection.recv() == 'release'
                if interrupt:
                    raise OSError('injected planning writer interruption')

        with forbid_providers(), mock.patch('queuetie.operations.atomic_write', side_effect=writer):
            _, report = _request(root)
        connection.send(('written', tuple(paths), report['operation_id']))
    except BaseException as error:
        connection.send(('error', type(error).__name__, getattr(error, 'code', None),
                         str(error), tuple(paths)))
    finally:
        connection.close()


def _planning_reader(root, connection):
    """Use ordinary Tracker(root), whose capture_project obtains LOCK_SH."""
    flock = fcntl.flock

    def observed(fd, operation):
        if operation == fcntl.LOCK_SH:
            connection.send(('attempting-shared-lock',))
        result = flock(fd, operation)
        if operation == fcntl.LOCK_SH:
            connection.send(('shared-lock-acquired',))
        return result

    try:
        # A separate descriptor in this spawned process proves the paused
        # writer owns a conflicting lock without depending on a timed sleep.
        fd = os.open(Path(root) / '.task-state.lock', os.O_RDONLY)
        try:
            try:
                flock(fd, fcntl.LOCK_SH | fcntl.LOCK_NB)
            except OSError as error:
                if error.errno not in (errno.EAGAIN, errno.EACCES):
                    raise
                connection.send(('shared-lock-unavailable',))
            else:
                raise AssertionError('paused planning writer did not exclude a shared reader')
        finally:
            os.close(fd)
        with forbid_providers(), mock.patch('queuetie.snapshots.fcntl.flock', side_effect=observed):
            tracker = Tracker(root)
            report = {
                'dispositions': {ident: task.disposition for ident, task in tracker.tasks.items()},
                'complete': {ident: tracker.tasks[ident].done for ident in TARGETS},
                'sequence': tracker.sequences['delivery'].items,
                'current': tracker.state['current'],
                'deferrals': tracker.state['deferrals'],
                'events': tracker.state['planning_events'],
                'completions': tracker.state['completions'],
                'pending_planning': tracker.state['pending_planning'],
            }
            # Ordinary inspection remains coherent after finalized state even
            # if an interrupted last write leaves the generated view stale.
            report['evidence'] = check_project(tracker, strict_evidence=True)['result']
            try:
                report['generated'] = check_project(
                    tracker, generated=True, strict_evidence=True)['result']
            except TaskError as error:
                report['generated'] = {'code': error.code, 'message': str(error)}
            connection.send(('read', report))
    except BaseException as error:
        connection.send(('error', type(error).__name__, getattr(error, 'code', None), str(error)))
    finally:
        connection.close()


class DispositionFoundationBarrierTests(ProductCase):
    def create(self, root):
        """One batch changes metadata, checkboxes, sequence, selection and hold."""
        with forbid_providers():
            initialize(root)
            for ident in (*TARGETS, '02.01', '02.02', '03.01'):
                add_task(root, ident, title='Retained ' + ident, model_override=deepcopy(PAIR))
            transition_tasks(root, ['02.01'], 'unplanned', reason='Already awaiting review')
            transition_tasks(root, ['02.02'], 'rejected', reason='Already declined with retained rationale')
            change_sequence(root, 'add', 'delivery', title='Explicit delivery', items=list(TARGETS))
            done_task(root, '01.01', message='Actual earlier implementation result, retained as evidence.')
            change_state(root, 'select', ident='01.02')
            change_state(root, 'defer', ident='01.03', reason='Current delivery hold', indefinite=True)
            tracker = Tracker(root)
            check_project(tracker, generated=True, strict_evidence=True)
        return tracker

    def exchange(self, root, *, stage, interrupt=False):
        context = multiprocessing.get_context('spawn')
        writer_parent, writer_child = context.Pipe()
        reader_parent, reader_child = context.Pipe()
        writer = context.Process(target=_paused_planning_writer,
                                 args=(root, writer_child, stage, interrupt))
        reader = context.Process(target=_planning_reader, args=(root, reader_child))
        try:
            writer.start()
            writer_child.close()
            self.assertTrue(writer_parent.poll(20), 'writer did not reach its publication barrier')
            self.assertEqual(writer_parent.recv(), ('paused', PUBLICATION_PATHS[:stage]))
            paused = managed(root)
            reader.start()
            reader_child.close()
            self.assertTrue(reader_parent.poll(20), 'reader did not probe the held writer lock')
            self.assertEqual(reader_parent.recv(), ('shared-lock-unavailable',))
            self.assertTrue(reader_parent.poll(20), 'reader did not attempt the shared snapshot lock')
            self.assertEqual(reader_parent.recv(), ('attempting-shared-lock',))
            # The writer remains paused while the child reaches the real flock.
            # No sleep or scheduling-order assumption authorizes an early read.
            self.assertFalse(reader_parent.poll(0.05), 'reader acquired the lock before writer release')
            writer_parent.send('release')
            self.assertTrue(writer_parent.poll(20), 'writer did not exit its publication barrier')
            written = writer_parent.recv()
            self.assertTrue(reader_parent.poll(20), 'reader did not acquire the released snapshot lock')
            self.assertEqual(reader_parent.recv(), ('shared-lock-acquired',))
            self.assertTrue(reader_parent.poll(20), 'reader did not finish after writer release')
            read = reader_parent.recv()
        finally:
            for process in (writer, reader):
                if process.pid is not None:
                    process.join(5)
                    if process.is_alive():
                        process.kill()
                        process.join(5)
            for connection in (writer_parent, writer_child, reader_parent, reader_child):
                connection.close()
        self.assertEqual(writer.exitcode, 0)
        self.assertEqual(reader.exitcode, 0)
        if interrupt:
            self.assertEqual(written[:3], ('error', 'OSError', None), written)
            self.assertIn('injected planning writer interruption', written[3])
            self.assertEqual(written[4], PUBLICATION_PATHS[:stage])
            # Only the writer's already completed replacements persist. The
            # reader does not recover, finalize or repair any generation.
            self.assertEqual(managed(root), paused)
        else:
            self.assertEqual(written[:2], ('written', PUBLICATION_PATHS), written)
        return written, read

    def assert_final_generation(self, report, original):
        self.assertEqual(report['dispositions'],
                         {**{ident: 'unplanned' for ident in TARGETS},
                          '02.01': 'unplanned', '02.02': 'rejected', '03.01': 'planned'})
        self.assertEqual(report['complete'], dict.fromkeys(TARGETS, False))
        self.assertEqual(report['sequence'], ())
        self.assertIsNone(report['current'])
        self.assertEqual(report['deferrals'], {})
        self.assertIsNone(report['pending_planning'])
        self.assertEqual(report['events'][:-1], original.state['planning_events'])
        self.assertEqual(report['events'][-1]['targets'], list(TARGETS))
        self.assertEqual(report['events'][-1]['reason'], REASON)
        self.assertFalse(report['events'][-1]['completion_evidence'])
        self.assertEqual(report['completions'], original.state['completions'])
        self.assertEqual(report['evidence'], 'ok')

    def test_reader_waits_for_complete_planning_generation_at_every_publication_stage(self):
        for stage in range(1, 5):
            with self.subTest(stage=stage):
                root = self.root / f'publication-{stage}'
                original = self.create(root)
                journal = managed(root)['DONE.md']
                written, read = self.exchange(root, stage=stage)
                self.assertEqual(read[0], 'read', read)
                self.assert_final_generation(read[1], original)
                self.assertEqual(read[1]['generated'], 'ok')
                self.assertEqual(read[1]['events'][-1]['operation_id'], written[2])
                self.assertEqual(managed(root)['DONE.md'], journal)

    def test_interrupted_catalogue_replace_releases_reader_to_pending_diagnostic_without_recovery(self):
        for recovery in ('retry', 'sync'):
            with self.subTest(recovery=recovery):
                root = self.root / recovery
                original = self.create(root)
                journal = managed(root)['DONE.md']
                _, read = self.exchange(root, stage=2, interrupt=True)
                self.assertEqual(read[:3], ('error', 'TaskError', 'recovery_pending'), read)
                self.assertIn('interrupted planning', read[3])
                state = decode_state(original.config.state.read_bytes(), 'pending task state')
                pending = state['pending_planning']
                self.assertIsNotNone(pending)
                self.assertEqual(state['planning_events'], original.state['planning_events'])
                raw = read_tasks(original.config.tasks)
                self.assertTrue(all(raw[ident].disposition == 'unplanned' and not raw[ident].done
                                    for ident in TARGETS))
                self.assertEqual(managed(root)['DONE.md'], journal)
                if recovery == 'retry':
                    _, result = _request(root)
                    self.assertTrue(result['recovered'])
                    self.assertEqual(result['operation_id'], pending['event']['operation_id'])
                else:
                    change_state(root, 'sync')
                tracker = Tracker(root)
                self.assertIsNone(tracker.state['pending_planning'])
                self.assertEqual(tracker.state['planning_events'],
                                 [*original.state['planning_events'], pending['event']])
                self.assertEqual(tracker.state['completions'], original.state['completions'])
                self.assertEqual(tracker.sequences['delivery'].items, ())
                self.assertEqual(managed(root)['DONE.md'], journal)
                check_project(tracker, generated=True, strict_evidence=True)
                settled = managed(root)
                change_state(root, 'sync')
                self.assertEqual(managed(root), settled)

    def test_interrupted_final_state_exposes_coherent_decision_and_requires_explicit_view_sync(self):
        original = self.create(self.root)
        journal = managed(self.root)['DONE.md']
        old_view = managed(self.root)['TODO.md']
        _, read = self.exchange(self.root, stage=3, interrupt=True)
        self.assertEqual(read[0], 'read', read)
        self.assert_final_generation(read[1], original)
        self.assertIsInstance(read[1]['generated'], dict)
        self.assertIn('TODO.md is stale', read[1]['generated']['message'])
        self.assertEqual(managed(self.root)['TODO.md'], old_view)
        event = read[1]['events'][-1]
        before_retry = managed(self.root)
        _, replay = _request(self.root)
        self.assertTrue(replay['already_applied'])
        self.assertEqual(replay['event'], event)
        self.assertEqual(managed(self.root), before_retry)
        change_state(self.root, 'sync')
        final = Tracker(self.root)
        self.assertEqual(final.state['planning_events'], read[1]['events'])
        self.assertEqual(final.state['completions'], original.state['completions'])
        self.assertEqual(managed(self.root)['DONE.md'], journal)
        self.assertNotEqual(managed(self.root)['TODO.md'][0], old_view[0])
        check_project(final, generated=True, strict_evidence=True)
