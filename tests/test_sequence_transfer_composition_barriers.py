"""Real-process visibility and compare-and-swap of a composed publication."""
import multiprocessing

from queuetie.operations import change_state, edit_task
from queuetie.tracker import Tracker
from queuetie.validation import check_project
from sequence_transfer_composition_support import rich, withdrawal
from sequence_transfer_support import managed
from test_product import ProductCase
from test_sequence_transfer_barriers import paused_writer, reader


class TransferCompositionBarrierTests(ProductCase):
    def setUp(self):
        super().setUp()
        self.before = rich(self.root)
        self.request = withdrawal(self.before)
        self.ctx = multiprocessing.get_context('spawn')
        self.processes, self.pipes = [], []
        self.addCleanup(self.cleanup_children)

    def cleanup_children(self):
        for process in self.processes:
            process.join(5)
            if process.is_alive():
                process.kill(); process.join(5)
        for pipe in self.pipes: pipe.close()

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
        writer_process, writer_pipe = self.start(paused_writer, interrupt=interrupt, request=self.request)
        self.assertEqual(self.receive(writer_pipe), ('paused',))
        paused = managed(self.root)
        reader_process, reader_pipe = self.start(reader, composition=True)
        self.assertEqual(self.receive(reader_pipe), ('excluded',))
        self.assertEqual(self.receive(reader_pipe), ('attempting',))
        self.assertFalse(reader_pipe.poll(0.05), 'reader crossed the held exclusive lock')
        writer_pipe.send('release')
        written = self.receive(writer_pipe)
        self.assertEqual(self.receive(reader_pipe), ('acquired',))
        read = self.receive(reader_pipe)
        writer_process.join(5); reader_process.join(5)
        self.assertEqual(writer_process.exitcode, 0)
        self.assertEqual(reader_process.exitcode, 0)
        if interrupt:
            self.assertEqual(written[:3], ('error', 'OSError', None))
            self.assertEqual(read[:3], ('error', 'TaskError', 'recovery_pending'))
            self.assertEqual(managed(self.root), paused)
            change_state(self.root, 'sync')
        else:
            self.assertEqual(written[0], 'written', written)
            self.assertEqual(read[0], 'read', read)
            data = read[1]
            self.assertEqual(data['dispositions']['01.01'], 'unplanned')
            self.assertEqual(data['dispositions']['03.01'], 'unplanned')
            self.assertEqual(data['sequences']['alpha'], ['G01.1'])
            self.assertIsNone(data['current'])
            self.assertEqual(list(data['deferrals']), ['09.02'])
            self.assertEqual(len(data['transfers']), 1)
            self.assertEqual(data['planning'][-1], data['transfers'][-1]['composition']['planning_event'])
            self.assertEqual(data['lifecycle'][-1], data['transfers'][-1]['composition']['correction_event'])
        check_project(Tracker(self.root), generated=True, strict_evidence=True)

    def test_reader_sees_all_companions_only_after_final_publication(self):
        self.exchange(False)

    def test_interrupted_reader_never_repairs_partial_companion_state(self):
        self.exchange(True)

    def concurrent(self, target, expected):
        process, pipe = self.start(paused_writer, before_lock=True, request=self.request)
        self.assertEqual(self.receive(pipe), ('paused',))
        edit_task(self.root, target, changes={'description': 'A concurrent definition café.'})
        edited = managed(self.root)
        pipe.send('release')
        answer = self.receive(pipe)
        process.join(5); self.assertEqual(process.exitcode, 0)
        self.assertEqual(answer[0], expected, answer)
        tracker = Tracker(self.root)
        self.assertEqual(tracker.tasks[target].description, 'A concurrent definition café.')
        if expected == 'error':
            self.assertEqual(answer[3]['reason'], 'stale_revision')
            self.assertEqual(managed(self.root), edited)
        else:
            self.assertEqual(tracker.tasks['01.01'].disposition, 'unplanned')
        check_project(tracker, generated=True, strict_evidence=True)

    def test_unsequenced_companion_edit_between_capture_and_lock_is_stale(self):
        self.concurrent('03.01', 'error')

    def test_unrelated_edit_between_capture_and_lock_is_preserved(self):
        self.concurrent('09.02', 'written')
