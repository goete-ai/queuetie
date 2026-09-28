"""25.02: real readers and concurrent writers around atomic transfer publication."""
from contextlib import contextmanager
import errno
import fcntl
import multiprocessing
import os
from pathlib import Path
from unittest import mock

from queuetie.errors import TaskError
from queuetie.operations import change_state, edit_task
from queuetie.sequence_transfer_operations import transfer_tasks
from queuetie.storage import atomic_write, state_lock
from queuetie.tracker import Tracker
from queuetie.validation import check_project
from sequence_transfer_support import create, move, managed, forbid_providers
from test_product import ProductCase


def paused_writer(root, pipe, *, interrupt=False, before_lock=False, request=None):
    """Block at an actual replacement or after the optimistic capture."""
    count = 0
    def barrier():
        pipe.send(('paused',))
        assert pipe.poll(30) and pipe.recv() == 'release'
        if interrupt:
            raise OSError('deliberately interrupted transfer writer')
    def replace(path, text):
        nonlocal count
        atomic_write(path, text)
        count += 1
        if count == 2:
            barrier()
    @contextmanager
    def lock(root):
        barrier()
        with state_lock(root) as held:
            yield held
    patch = (mock.patch('queuetie.sequence_transfer_operations.state_lock', side_effect=lock)
             if before_lock else mock.patch('queuetie.operations.atomic_write', side_effect=replace))
    try:
        with forbid_providers(), patch:
            _, report = transfer_tasks(root, move() if request is None else request)
        pipe.send(('written', report['operation_id']))
    except BaseException as error:
        pipe.send(('error', type(error).__name__, getattr(error, 'code', None),
                   getattr(error, 'details', {}), str(error)))
    finally:
        pipe.close()


def reader(root, pipe, *, composition=False):
    flock = fcntl.flock
    def observed(fd, operation):
        if operation == fcntl.LOCK_SH:
            pipe.send(('attempting',))
        value = flock(fd, operation)
        if operation == fcntl.LOCK_SH:
            pipe.send(('acquired',))
        return value
    try:
        fd = os.open(Path(root) / '.task-state.lock', os.O_RDONLY)
        try:
            try:
                flock(fd, fcntl.LOCK_SH | fcntl.LOCK_NB)
            except OSError as error:
                assert error.errno in (errno.EAGAIN, errno.EACCES)
                pipe.send(('excluded',))
            else:
                raise AssertionError('reader was not excluded by paused writer')
        finally:
            os.close(fd)
        with forbid_providers(), mock.patch('queuetie.snapshots.fcntl.flock', side_effect=observed):
            tracker = Tracker(root)
        if composition:
            pipe.send(('read', dict(dispositions={i: t.disposition for i, t in tracker.tasks.items()},
                       sequences={n: list(s.items) for n, s in tracker.sequences.items()},
                       current=tracker.state['current'], deferrals=tracker.state['deferrals'],
                       planning=tracker.state['planning_events'], lifecycle=tracker.state['lifecycle'],
                       transfers=tracker.state['sequence_transfers'])))
        else:
            pipe.send(('read', {n: list(s.items) for n, s in tracker.sequences.items()},
                       len(tracker.state['sequence_transfers'])))
    except BaseException as error:
        pipe.send(('error', type(error).__name__, getattr(error, 'code', None), str(error)))
    finally:
        pipe.close()


class SequenceTransferBarrierTests(ProductCase):
    def setUp(self):
        super().setUp()
        self.before = create(self.root)
        self.ctx = multiprocessing.get_context('spawn')
        self.processes = []
        self.pipes = []
        self.addCleanup(self.cleanup_children)

    def cleanup_children(self):
        for process in self.processes:
            process.join(5)
            if process.is_alive():
                process.kill(); process.join(5)
        for pipe in self.pipes:
            pipe.close()

    def start(self, target, **kwargs):
        parent, child = self.ctx.Pipe()
        process = self.ctx.Process(target=target, args=(self.root, child), kwargs=kwargs)
        process.start(); child.close()
        self.processes.append(process); self.pipes.append(parent)
        return process, parent

    def receive(self, pipe):
        self.assertTrue(pipe.poll(30), 'child did not reach its deterministic barrier')
        return pipe.recv()

    def exchange(self, interrupt):
        writer_process, writer_pipe = self.start(paused_writer, interrupt=interrupt)
        self.assertEqual(self.receive(writer_pipe), ('paused',))
        paused = managed(self.root)
        reader_process, reader_pipe = self.start(reader)
        self.assertEqual(self.receive(reader_pipe), ('excluded',))
        self.assertEqual(self.receive(reader_pipe), ('attempting',))
        self.assertFalse(reader_pipe.poll(0.05), 'reader crossed a held exclusive lock')
        writer_pipe.send('release')
        written = self.receive(writer_pipe)
        self.assertEqual(self.receive(reader_pipe), ('acquired',))
        read = self.receive(reader_pipe)
        writer_process.join(5); reader_process.join(5)
        self.assertEqual(writer_process.exitcode, 0)
        self.assertEqual(reader_process.exitcode, 0)
        if interrupt:
            self.assertEqual(written[:3], ('error', 'OSError', None))
            self.assertEqual(managed(self.root), paused, 'reader must not repair pending state')
            self.assertEqual(read[:3], ('error', 'TaskError', 'recovery_pending'))
        else:
            self.assertEqual(written[0], 'written')
            self.assertEqual(read, ('read', {'alpha': ['01.01', '01.03'],
                                           'beta': ['01.02', '02.01'], 'empty': []}, 1))
        return written

    def test_reader_sees_only_final_multi_sequence_generation(self):
        self.exchange(False)
        check_project(Tracker(self.root), generated=True, strict_evidence=True)

    def test_reader_of_interrupted_transfer_refuses_without_recovery(self):
        self.exchange(True)
        change_state(self.root, 'sync')
        tracker = Tracker(self.root)
        self.assertEqual(tracker.sequences['beta'].items, ('01.02', '02.01'))
        self.assertEqual(len(tracker.state['sequence_transfers']), 1)
        check_project(tracker, generated=True, strict_evidence=True)

    def concurrent_edit(self, target, expected):
        process, pipe = self.start(paused_writer, before_lock=True)
        self.assertEqual(self.receive(pipe), ('paused',))
        edit_task(self.root, target, changes={'title': 'Concurrent café prose; never overwrite it.'})
        after_edit = managed(self.root)
        pipe.send('release')
        answer = self.receive(pipe)
        process.join(5); self.assertEqual(process.exitcode, 0)
        self.assertEqual(answer[0], expected, answer)
        tracker = Tracker(self.root)
        self.assertIn('Concurrent café prose', tracker.tasks[target].body)
        if expected == 'error':
            self.assertEqual(answer[3]['reason'], 'stale_revision')
            self.assertEqual(managed(self.root), after_edit)
        else:
            self.assertEqual(tracker.sequences['beta'].items, ('01.02', '02.01'))
        check_project(tracker, generated=True, strict_evidence=True)

    def test_unrelated_writer_between_review_and_lock_is_retained(self):
        self.concurrent_edit('09.02', 'written')

    def test_target_writer_between_review_and_lock_invalidates_proposal(self):
        self.concurrent_edit('01.02', 'error')
