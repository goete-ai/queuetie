"""Receipt recovery at each before/after replacement boundary, with exact CAS."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
from unittest import mock
from queuetie.completion_state import state_digest
from queuetie.errors import TaskError
from queuetie.journal import read_journal
from queuetie.operations import add_task, done_task, initialize, change_state, edit_task
from queuetie.removal import remove_tasks
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker
from test_product import ProductCase


class CompletionRecoveryTests(ProductCase):
    def interrupt(self, *, step=2, after=False, no_message=False, root=None):
        root=root or self.root
        counter=0
        def writer(path,text):
            nonlocal counter
            counter+=1
            if counter==step and not after:raise OSError('injected boundary before replace')
            atomic_write(path,text)
            if counter==step and after:raise OSError('injected boundary after replace/fsync')
        with mock.patch('queuetie.operations.atomic_write',side_effect=writer):
            with self.assertRaises(OSError):
                done_task(root,'01.01',**({'no_message':True} if no_message else {'message':'Recovery result.'}))

    def test_before_and_after_all_publication_boundaries_sync_and_retry(self):
        for no_message in (False,True):
            for after in (False,True):
                for step in range(1,6):
                    for recovery in ('sync','retry'):
                        with self.subTest(no_message=no_message,after=after,step=step,recovery=recovery),tempfile.TemporaryDirectory() as folder:
                            root=Path(folder);initialize(root);add_task(root,'01.01',title='Recoverable')
                            change_state(root,'select',ident='01.01')
                            self.interrupt(step=step,after=after,no_message=no_message,root=root)
                            state=json.loads((root/'task-state.json').read_text())
                            pending=state.get('pending_completion') is not None
                            if pending:
                                with self.assertRaisesRegex(TaskError,'interrupted completion'):
                                    Tracker(root)
                            catalogue=(root/'TASKS.md').read_text()
                            entries=read_journal(root/'DONE.md').records
                            if '- [x]' in catalogue:self.assertEqual(len(entries),1)
                            if recovery=='sync':
                                change_state(root,'sync')
                                # Before the intent write there was no committed request.
                                if step==1 and not after:
                                    self.assertFalse(Tracker(root).tasks['01.01'].done)
                                    done_task(root,'01.01',**({'no_message':True} if no_message else {'message':'Recovery result.'}))
                            else:
                                done_task(root,'01.01',**({'no_message':True} if no_message else {'message':'Recovery result.'}))
                            tracker=Tracker(root)
                            self.assertTrue(tracker.tasks['01.01'].done)
                            self.assertIsNone(tracker.state['pending_completion'])
                            self.assertIsNone(tracker.active())
                            self.assertEqual(len(read_journal(root/'DONE.md').records),1)
                            self.assertEqual((root/'TODO.md').read_text(),tracker.markdown())

    def test_unrelated_writers_and_different_message_cannot_finish_pending_intent(self):
        self.setup_tasks();self.interrupt(step=3)
        before=self.files()
        calls=[lambda:done_task(self.root,'01.02',message='Recovery result.'),
               lambda:done_task(self.root,'01.01',message='Changed result.'),
               lambda:edit_task(self.root,'01.02',changes={'title':'New title'}),
               lambda:add_task(self.root,'01.03',title='New task'),
               lambda:remove_tasks(self.root,['01.02']),
               lambda:remove_tasks(self.root,['01.02'],dry_run=True),
               lambda:change_state(self.root,'select',clear=True)]
        for call in calls:
            with self.assertRaisesRegex(TaskError,'pending'):call()
            self.assertEqual(before,self.files())
        change_state(self.root,'sync');self.cli('check','--generated','--strict-evidence')

    def test_every_editor_changed_input_is_preserved_on_refused_recovery(self):
        for name in ('TASKS.md','DONE.md','TODO.md','queuetie.toml','task-policy.json','task-state.json'):
            with self.subTest(name=name),tempfile.TemporaryDirectory() as folder:
                root=Path(folder);initialize(root);add_task(root,'01.01',title='Keep')
                self.interrupt(step=3,root=root)
                path=root/name
                if name=='task-policy.json':path.write_text('{"schema":1,"optional_groups":["90"]}\n')
                elif name=='task-state.json':
                    value=json.loads(path.read_text());value['current']={'task':'01.01','reason':'Editor selection','at_commit':None}
                    path.write_text(json.dumps(value))
                else:path.write_bytes(path.read_bytes()+b'\n# External edit\n')
                before={p.name:p.read_bytes() for p in root.iterdir() if p.is_file()}
                with self.assertRaises(TaskError):change_state(root,'sync')
                self.assertEqual(before,{p.name:p.read_bytes() for p in root.iterdir() if p.is_file()})

    def test_pending_receipt_payload_and_cycle_tampering_rejected(self):
        self.setup_tasks();self.interrupt(step=3)
        path=self.root/'task-state.json';original=json.loads(path.read_text())
        for field,value in [('payload','Altered payload.'),('task','01.02')]:
            changed=deepcopy(original);changed['pending_completion'][field]=value
            path.write_text(json.dumps(changed));before=self.files()
            with self.subTest(field=field),self.assertRaises(TaskError):change_state(self.root,'sync')
            self.assertEqual(before,self.files())
        path.write_text(json.dumps(original));change_state(self.root,'sync')

    def test_readers_diagnose_pending_work_without_changing_any_file(self):
        self.setup_tasks();self.interrupt(step=3);before=self.files()
        for args in [('status',),('status','01.01'),('plan',),('check',),('check','--generated')]:
            self.assertIn('interrupted completion',self.cli(*args,expected=2).stderr)
            self.assertEqual(before,self.files())

    def test_recovery_can_itself_be_interrupted_and_retried(self):
        self.setup_tasks();self.interrupt(step=2)
        def writer(path,text):
            atomic_write(path,text)
            if path.name=='TASKS.md':raise OSError('second interruption')
        with mock.patch('queuetie.operations.atomic_write',side_effect=writer):
            with self.assertRaises(OSError):change_state(self.root,'sync')
        change_state(self.root,'sync');self.cli('check','--generated','--strict-evidence')
        self.assertEqual(len(read_journal(self.root/'DONE.md').records),1)

    def test_recovery_uses_recorded_event_not_current_head_or_old_history(self):
        self.setup_tasks();done_task(self.root,'01.01',message='Old history.')
        path=self.root/'TASKS.md';path.write_bytes(path.read_bytes().replace(b'- [x] **01.01',b'- [ ] **01.01'))
        change_state(self.root,'sync');self.interrupt(step=3)
        pending=json.loads((self.root/'task-state.json').read_text())['pending_completion']
        change_state(self.root,'sync')
        records=read_journal(self.root/'DONE.md').records
        self.assertEqual(len(records),2);self.assertEqual(records[-1].cycle,pending['event']['cycle'])
        self.assertEqual(records[-1].payload,'Recovery result.\n')

    def test_after_catalogue_without_intended_evidence_is_rejected(self):
        self.setup_tasks();old=(self.root/'DONE.md').read_bytes();self.interrupt(step=4)
        (self.root/'DONE.md').write_bytes(old);before=self.files()
        with self.assertRaisesRegex(TaskError,'evidence-first'):
            change_state(self.root,'sync')
        self.assertEqual(before,self.files())

    def test_directory_fsync_failure_after_real_intent_replace_is_recoverable(self):
        import os
        import stat
        self.setup_tasks();real_fsync=os.fsync;failed=False
        def fail_directory(fd):
            nonlocal failed
            if stat.S_ISDIR(os.fstat(fd).st_mode) and not failed:
                failed=True
                raise OSError('injected directory fsync failure after replacement')
            return real_fsync(fd)
        with mock.patch('queuetie.storage.os.fsync',side_effect=fail_directory):
            with self.assertRaisesRegex(OSError,'directory fsync'):
                done_task(self.root,'01.01',message='Durability boundary.')
        self.assertTrue(failed)
        with self.assertRaisesRegex(TaskError,'interrupted completion'):Tracker(self.root)
        change_state(self.root,'sync')
        self.cli('check','--generated','--strict-evidence')
        self.assertEqual(len(read_journal(self.root/'DONE.md').records),1)
