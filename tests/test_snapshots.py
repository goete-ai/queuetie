"""Deterministic process barriers exercise coherent, side-effect-free inspections."""
from __future__ import annotations
import fcntl
import multiprocessing
import os
from pathlib import Path
from unittest import mock
from queuetie.errors import TaskError
from queuetie.operations import done_task, edit_task, change_state, initialize, add_task
from queuetie.snapshots import capture_project
from queuetie.storage import atomic_write, snapshot
from queuetie.tracker import Tracker
from queuetie.validation import check_project
from test_product import ProductCase


def _paused_writer(root, pipe, step, abort):
    count=0
    try:
        def writer(path,text):
            nonlocal count
            atomic_write(path,text);count+=1
            if count==step:
                pipe.send('paused')
                assert pipe.recv()=='continue'
                if abort:raise OSError('injected interrupted writer')
        with mock.patch('queuetie.operations.atomic_write',side_effect=writer):
            done_task(root,'01.01',message='Barrier result.')
        pipe.send('written')
    except Exception as error:
        pipe.send(str(error))
    finally:pipe.close()


def _reader(root, pipe):
    real=fcntl.flock
    def observed(fd,operation):
        if operation==fcntl.LOCK_SH:pipe.send('attempting shared lock')
        return real(fd,operation)
    try:
        with mock.patch('queuetie.snapshots.fcntl.flock',side_effect=observed):
            tracker=Tracker(root)
            check_project(tracker,generated=True,strict_evidence=True)
            pipe.send(('ok',tracker.tasks['01.01'].done,tracker.state.get('pending_completion')))
    except Exception as error:pipe.send(('error',str(error)))
    finally:pipe.close()


class SnapshotTests(ProductCase):
    def test_reader_waits_for_cooperating_writer_at_each_publication_step(self):
        context=multiprocessing.get_context('spawn')
        for step in range(1,6):
            root=self.root/str(step);initialize(root);add_task(root,'01.01',title='Barrier task')
            writer_parent,writer_child=context.Pipe();reader_parent,reader_child=context.Pipe()
            writer=context.Process(target=_paused_writer,args=(root,writer_child,step,False))
            reader=context.Process(target=_reader,args=(root,reader_child))
            try:
                writer.start();self.assertTrue(writer_parent.poll(15));self.assertEqual(writer_parent.recv(),'paused')
                reader.start();self.assertTrue(reader_parent.poll(15));self.assertEqual(reader_parent.recv(),'attempting shared lock')
                self.assertFalse(reader_parent.poll())
                writer_parent.send('continue')
                self.assertTrue(writer_parent.poll(15));self.assertEqual(writer_parent.recv(),'written')
                self.assertTrue(reader_parent.poll(15));self.assertEqual(reader_parent.recv(),('ok',True,None))
            finally:
                for process in (writer,reader):
                    if process.pid:
                        process.join(5)
                        if process.is_alive():process.kill();process.join(5)
                for pipe in (writer_parent,writer_child,reader_parent,reader_child):pipe.close()
            self.assertEqual(writer.exitcode,0);self.assertEqual(reader.exitcode,0)

    def test_waiting_reader_reports_interrupted_receipt_without_recovery(self):
        self.setup_tasks();context=multiprocessing.get_context('spawn')
        wp,wc=context.Pipe();rp,rc=context.Pipe()
        writer=context.Process(target=_paused_writer,args=(self.root,wc,2,True))
        reader=context.Process(target=_reader,args=(self.root,rc))
        try:
            writer.start();self.assertTrue(wp.poll(15));self.assertEqual(wp.recv(),'paused')
            reader.start();self.assertTrue(rp.poll(15));self.assertEqual(rp.recv(),'attempting shared lock')
            wp.send('continue');self.assertTrue(wp.poll(15));self.assertIn('interrupted writer',wp.recv())
            self.assertTrue(rp.poll(15));result=rp.recv();self.assertEqual(result[0],'error')
            self.assertIn('interrupted completion',result[1])
        finally:
            for process in (writer,reader):
                if process.pid:
                    process.join(5)
                    if process.is_alive():process.kill();process.join(5)
            for pipe in (wp,wc,rp,rc):pipe.close()
        self.assertIn('pending_completion',(self.root/'task-state.json').read_text())
        change_state(self.root,'sync')

    def test_absent_lock_does_not_get_created_by_any_read(self):
        self.setup_tasks();(self.root/'.task-state.lock').unlink()
        before=self.files()
        for args in [('status',),('status','01.01'),('status','--sequence'),('plan',),('check','--generated')]:
            self.cli(*args);self.assertEqual(before,self.files())
            self.assertFalse((self.root/'.task-state.lock').exists())

    def test_existing_lock_is_opened_read_only_and_mtimes_do_not_change(self):
        self.setup_tasks();lock=self.root/'.task-state.lock';lock.chmod(0o400)
        before=self.files();real=os.open;opened=[]
        def read_open(path,flags,*args,**kwargs):
            if Path(path).resolve()==lock.resolve():
                self.assertFalse(flags & (os.O_CREAT|os.O_RDWR|os.O_WRONLY|os.O_TRUNC))
                opened.append(path)
            return real(path,flags,*args,**kwargs)
        with mock.patch('queuetie.snapshots.os.open',side_effect=read_open):
            check_project(Tracker(self.root),generated=True)
        self.assertTrue(opened);self.assertEqual(before,self.files())
        lock.chmod(0o600)

    def test_first_writer_lock_creation_during_read_forces_recapture(self):
        self.setup_tasks();lock=self.root/'.task-state.lock';lock.unlink();calls=0
        def snapshots(paths):
            nonlocal calls
            calls+=1
            result=snapshot(paths)
            if calls==1:edit_task(self.root,'01.01',changes={'title':'New coherent title'})
            return result
        with mock.patch('queuetie.snapshots.snapshot',side_effect=snapshots):
            tracker=Tracker(self.root)
        self.assertEqual(tracker.tasks['01.01'].title,'New coherent title')
        self.assertGreaterEqual(calls,4)
        check_project(tracker,generated=True)

    def test_repeated_noncooperating_changes_return_conflict_not_mixed_results(self):
        self.setup_tasks();calls=0
        def snapshots(paths):
            nonlocal calls
            calls+=1;result=snapshot(paths)
            path=self.root/'DONE.md';path.write_bytes(path.read_bytes()+b'\n')
            return result
        with mock.patch('queuetie.snapshots.snapshot',side_effect=snapshots):
            with self.assertRaisesRegex(TaskError,'changed repeatedly'):
                Tracker(self.root)
        self.assertEqual(calls,6)

    def test_check_uses_captured_journal_and_todo_not_live_rereads(self):
        self.setup_tasks();done_task(self.root,'01.01',message='Known result.')
        tracker=Tracker(self.root)
        (self.root/'DONE.md').write_bytes(b'\xff')
        (self.root/'TODO.md').write_text('New corrupt view')
        with mock.patch('pathlib.Path.read_bytes',side_effect=AssertionError('unexpected reread')):
            self.assertEqual(check_project(tracker,generated=True)['result'],'ok')
        self.cli('check',expected=2)

    def test_snapshot_captures_head_once(self):
        self.setup_tasks()
        with mock.patch('queuetie.snapshots.git_head',return_value=None) as read_head:
            tracker=Tracker(self.root);tracker.plan();tracker.status('01.01');check_project(tracker)
        read_head.assert_called_once()

    def test_test_runner_is_import_safe_for_spawn(self):
        import subprocess
        import sys
        from test_product import ROOT
        result=subprocess.run([sys.executable,'-c',
            "import runpy,sys; runpy.run_path(sys.argv[1], run_name='__mp_main__'); print('imported only')",
            str(ROOT/'scripts/test.py')],text=True,capture_output=True,timeout=10)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        self.assertEqual(result.stdout,'imported only\n');self.assertEqual(result.stderr,'')
