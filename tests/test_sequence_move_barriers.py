"""Public move CLI acquisition/recovery crosses real processes without a held read lock."""
from contextlib import redirect_stderr, redirect_stdout
import io
import json
import multiprocessing
from pathlib import Path
from unittest import mock

from queuetie.cli import main
from queuetie.operations import edit_task, change_state
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker
from queuetie.validation import check_project
from sequence_move_support import MoveCase, inline
from sequence_transfer_support import managed, move, forbid_providers


def blocked_input(root, pipe, raw):
    class Input:
        read_once = False
        def read(self, count):
            if self.read_once:
                return b''
            self.read_once = True
            pipe.send('reading')
            assert pipe.poll(30) and pipe.recv() == 'release'
            return raw
    try:
        with mock.patch('sys.stdin', Input()), redirect_stdout(io.StringIO()) as out, \
             redirect_stderr(io.StringIO()) as err, forbid_providers():
            code = main(['--root', str(root), 'move', '--request-file', '-', '--json'])
        pipe.send((code, out.getvalue(), err.getvalue()))
    except BaseException as error:
        pipe.send(('exception', repr(error)))
    finally:
        pipe.close()


class MoveBarrierTests(MoveCase):
    def start(self):
        context = multiprocessing.get_context('spawn')
        parent, child = context.Pipe()
        process = context.Process(target=blocked_input, args=(self.root, child, json.dumps(move()).encode()))
        process.start(); child.close()
        def cleanup():
            if process.is_alive(): process.kill()
            process.join(5); parent.close()
        self.addCleanup(cleanup)
        self.assertTrue(parent.poll(30))
        self.assertEqual(parent.recv(), 'reading')
        return process, parent

    def finish(self, process, pipe, *, code):
        pipe.send('release')
        self.assertTrue(pipe.poll(30))
        row = pipe.recv()
        self.assertEqual(row[0], code, row)
        self.assertEqual(row[2] if code == 0 else row[1], '')
        process.join(10)
        self.assertEqual(process.exitcode, 0)
        return json.loads(row[1] if code == 0 else row[2])

    def test_slow_input_does_not_hold_a_lock_and_retains_independent_writer_progress(self):
        process, pipe = self.start()
        edit_task(self.root, '09.02', changes={'description': 'Another writer completes while input is blocked.'})
        self.finish(process, pipe, code=0)
        tracker = Tracker(self.root)
        self.assertEqual(tracker.tasks['09.02'].description, 'Another writer completes while input is blocked.')
        self.assertEqual(tracker.sequences['beta'].items, ('01.02', '02.01'))

    def test_rebound_project_during_slow_stdin_refuses_without_overwriting_it(self):
        process, pipe = self.start()
        config = self.root/'queuetie.toml'
        config.write_bytes(config.read_bytes()+b'\n# independent configuration change\n')
        saved = managed(self.root)
        row = self.finish(process, pipe, code=2)
        self.assertEqual(row['error']['code'], 'conflict')
        self.assertEqual(managed(self.root), saved)

    def test_publication_io_failure_preview_refusal_and_exact_recovery_share_the_envelope(self):
        writes = []
        def interrupt(path, text):
            atomic_write(path, text); writes.append(path)
            if len(writes) == 2:
                raise OSError('real replacement completed before test interruption')
        with mock.patch('queuetie.operations.atomic_write', side_effect=interrupt), forbid_providers():
            error = self.call(*inline(move()), code=2)
        self.assertEqual(error['code'], 'io_error')
        saved = managed(self.root)
        error = self.call(*inline(move()), '--dry-run', code=2)
        self.assertEqual(error['code'], 'recovery_pending')
        self.assertEqual(managed(self.root), saved)
        result = self.call(*inline(move()))
        self.assertTrue(result['recovered'])
        self.assertEqual(len(Tracker(self.root).state['sequence_transfers']), 1)
        check_project(Tracker(self.root), generated=True, strict_evidence=True)

    def test_request_file_recovery_also_checks_input_binding_before_writing(self):
        writes = []
        def interrupt(path, text):
            atomic_write(path, text); writes.append(path)
            if len(writes) == 1: raise OSError('pending intent saved')
        with mock.patch('queuetie.operations.atomic_write', side_effect=interrupt):
            self.call(*inline(move()), code=2)
        path = self.request_file(move())
        from queuetie.text_input import _bounded_read
        captured = []
        def read(stream, limit, kind):
            raw = _bounded_read(stream, limit, kind)
            config = self.root/'queuetie.toml'
            config.write_bytes(config.read_bytes()+b'\n# changed during pending input\n')
            captured.append(managed(self.root)); return raw
        with mock.patch('queuetie.text_input._bounded_read', side_effect=read):
            error = self.call('--request-file', path, code=2)
        self.assertEqual(error['code'], 'conflict')
        self.assertEqual(managed(self.root), captured[0])

    def test_host_interruption_is_typed_and_never_masquerades_as_an_empty_result(self):
        saved = managed(self.root)
        with mock.patch('queuetie.sequence_transfer_operations._load', side_effect=KeyboardInterrupt):
            error = self.call(*inline(move()), code=130)
        self.assertEqual(error['code'], 'interrupted')
        self.assertEqual(managed(self.root), saved)

    def test_broken_output_pipe_does_not_reapply_or_undo_an_accepted_move(self):
        with mock.patch('queuetie.cli.write_json', side_effect=BrokenPipeError):
            with redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err:
                code = main(['--root', str(self.root), 'move', *inline(move()), '--json'])
        self.assertEqual(code, 0)
        self.assertEqual(out.getvalue()+err.getvalue(), '')
        tracker = Tracker(self.root)
        self.assertEqual(len(tracker.state['sequence_transfers']), 1)
        self.assertEqual(tracker.sequences['beta'].items, ('01.02', '02.01'))
