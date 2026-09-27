"""Correction fault injection: intent, catalogue, final state and derived TODO."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
from unittest import mock
from queuetie.errors import TaskError
from queuetie.lifecycle import reopen_task, restore_task
from queuetie.operations import initialize,add_task,done_task,change_state,edit_task
from queuetie.removal import remove_tasks
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker
from test_product import ProductCase


class LifecycleRecoveryTests(ProductCase):
    def setup_operation(self, root, operation):
        initialize(root);add_task(root,'01.01',title='Recover café');add_task(root,'01.02',title='Other')
        if operation=='reopen':done_task(root,'01.01',message='Verified once.')
        if operation=='restore':remove_tasks(root,['01.01'])

    def invoke(self, root, operation):
        return (reopen_task(root,'01.01',reason='Correct the claim') if operation=='reopen'
                else restore_task(root,'01.01',reason='Recover identity'))

    def interrupt(self, root, operation, step=2, after=False):
        count=0
        def write(path,text):
            nonlocal count
            count+=1
            if count==step and not after:raise OSError('injected correction interruption')
            atomic_write(path,text)
            if count==step and after:raise OSError('injected correction interruption')
        with mock.patch('queuetie.operations.atomic_write',side_effect=write),self.assertRaises(OSError):
            self.invoke(root,operation)

    def test_sync_and_exact_retry_before_and_after_every_publication_stage(self):
        for operation in ('reopen','restore'):
            for step in range(1,5):
                for after in (False,True):
                    for recovery in ('sync','retry'):
                        with self.subTest(operation=operation,step=step,after=after,recovery=recovery),tempfile.TemporaryDirectory() as directory:
                            root=Path(directory);self.setup_operation(root,operation)
                            journal=(root/'DONE.md').read_bytes()
                            self.interrupt(root,operation,step,after)
                            state=json.loads((root/'task-state.json').read_text())
                            if state.get('pending_lifecycle'):
                                with self.assertRaisesRegex(TaskError,'interrupted lifecycle'):Tracker(root)
                            if recovery=='sync':
                                change_state(root,'sync')
                                if step==1 and not after:self.invoke(root,operation)
                            else:self.invoke(root,operation)
                            tracker=Tracker(root)
                            self.assertIsNone(tracker.state['pending_lifecycle'])
                            self.assertFalse(tracker.tasks['01.01'].done)
                            self.assertEqual(sum(e['operation']==operation for e in tracker.state['lifecycle']),1)
                            self.assertEqual((root/'DONE.md').read_bytes(),journal)
                            self.assertEqual((root/'TODO.md').read_text(),tracker.markdown())
                            self.invoke(root,operation)
                            self.assertEqual(len(Tracker(root).state['lifecycle']),len(tracker.state['lifecycle']))

    def test_changed_inputs_refuse_recovery_without_overwriting_any_file(self):
        for operation in ('reopen','restore'):
            for name in ('TASKS.md','DONE.md','TODO.md','queuetie.toml','task-policy.json','task-state.json'):
                with self.subTest(operation=operation,name=name),tempfile.TemporaryDirectory() as directory:
                    root=Path(directory);self.setup_operation(root,operation);self.interrupt(root,operation)
                    path=root/name
                    if name=='task-state.json':
                        value=json.loads(path.read_text());value['selections'].append({'task':'01.02','reason':'External','at_commit':None})
                        path.write_text(json.dumps(value))
                    elif name=='task-policy.json':path.write_text('{"schema":1,"optional_groups":["90"]}\n')
                    else:path.write_bytes(path.read_bytes()+b'\n# External edit\n')
                    before={p.name:p.read_bytes() for p in root.iterdir() if p.is_file()}
                    with self.assertRaises(TaskError):change_state(root,'sync')
                    self.assertEqual(before,{p.name:p.read_bytes() for p in root.iterdir() if p.is_file()})

    def test_pending_correction_blocks_readers_other_writers_and_changed_requests(self):
        self.setup_operation(self.root,'reopen');self.interrupt(self.root,'reopen')
        before=self.files()
        for args in [('status',),('plan',),('check',),('reopen','01.01','--reason','Changed'),
                     ('reopen','01.01','--reason','Correct the claim','--dry-run'),
                     ('done','01.02','-m','Evidence'),('remove','01.02'),('restore','01.01'),
                     ('edit','01.02','--title','Changed'),('select','--clear'),('init',)]:
            self.cli(*args,expected=2);self.assertEqual(before,self.files())
        self.cli('sync');self.cli('check','--generated','--strict-evidence')

    def test_recovery_can_be_interrupted_again_without_duplicate_events(self):
        for operation in ('reopen','restore'):
            with self.subTest(operation=operation),tempfile.TemporaryDirectory() as directory:
                root=Path(directory);self.setup_operation(root,operation);self.interrupt(root,operation)
                def write(path,text):
                    atomic_write(path,text)
                    if path.name=='TASKS.md':raise OSError('second interruption')
                with mock.patch('queuetie.operations.atomic_write',side_effect=write),self.assertRaises(OSError):
                    change_state(root,'sync')
                change_state(root,'sync')
                self.assertEqual(sum(e['operation']==operation for e in Tracker(root).state['lifecycle']),1)

    def test_malformed_or_semantically_tampered_receipt_is_not_applied(self):
        self.setup_operation(self.root,'reopen');self.interrupt(self.root,'reopen')
        path=self.root/'task-state.json';original=json.loads(path.read_text())
        variations=[]
        for field,value in [('event',[]),('edits',[]),('files',{}),('after_tasks','bogus')]:
            altered=deepcopy(original);altered['pending_lifecycle'][field]=value;variations.append(altered)
        altered=deepcopy(original);altered['pending_lifecycle']['edits'][0]['after']='X';variations.append(altered)
        altered=deepcopy(original);altered['pending_lifecycle']['event']['completion_counts']['01.01']=0;variations.append(altered)
        for altered in variations:
            path.write_text(json.dumps(altered));before=self.files()
            self.cli('sync',expected=2);self.assertEqual(before,self.files())
        path.write_text(json.dumps(original));self.cli('sync')

    def test_completed_restoration_has_three_changed_files_and_keeps_derived_view(self):
        # Keep the inherited test identity; live counts now add a fourth publication stage.
        for step in range(1,5):
            for after in (False,True):
                with self.subTest(step=step,after=after),tempfile.TemporaryDirectory() as directory:
                    root=Path(directory);initialize(root);add_task(root,'01.01',title='Completed')
                    done_task(root,'01.01',message='Verified');remove_tasks(root,['01.01'],allow_done=True)
                    todo=(root/'TODO.md').read_bytes();journal=(root/'DONE.md').read_bytes()
                    old_count=b'**Planning dispositions (live):** 0 planned; 0 unplanned; 0 rejected.'
                    new_count=b'**Planning dispositions (live):** 1 planned; 0 unplanned; 0 rejected.'
                    self.assertEqual(todo.count(old_count),1)
                    expected_todo=todo.replace(old_count,new_count,1)
                    self.interrupt(root,'restore',step,after)
                    change_state(root,'sync')
                    if step==1 and not after:self.invoke(root,'restore')
                    self.assertTrue(Tracker(root).tasks['01.01'].done)
                    self.assertEqual((root/'TODO.md').read_bytes(),expected_todo)
                    self.assertEqual((root/'DONE.md').read_bytes(),journal)

    def test_changed_well_formed_intent_fields_are_detected_before_recovery(self):
        self.setup_operation(self.root,'reopen');self.interrupt(self.root,'reopen')
        path=self.root/'task-state.json';original=json.loads(path.read_text())
        for field,value in [('reason','Different but nonempty rationale'),('operation_id','a'*32),
                            ('recorded_at','2026-01-01T01:00:00+00:00'),('head','a'*40)]:
            altered=deepcopy(original);altered['pending_lifecycle']['event'][field]=value
            path.write_text(json.dumps(altered));before=self.files()
            result=self.cli('sync',expected=2)
            self.assertIn('intent digest',result.stderr);self.assertEqual(before,self.files())
        path.write_text(json.dumps(original));self.cli('sync')

    def test_rehashed_arbitrary_catalogue_edit_still_is_not_an_authorized_correction(self):
        from queuetie.lifecycle_state import intent_digest
        from queuetie.completion_state import digest
        self.setup_operation(self.root,'reopen');self.interrupt(self.root,'reopen')
        path=self.root/'task-state.json';state=json.loads(path.read_text());receipt=state['pending_lifecycle']
        catalogue=(self.root/'TASKS.md').read_text()
        start=catalogue.index('Recover café')
        receipt['edits'].append(dict(start=start,before='Recover café',after='Overwritten title'))
        receipt['edits'].sort(key=lambda e:e['start'])
        from queuetie.lifecycle import _apply
        receipt['after_tasks']=digest(_apply(catalogue,receipt['edits']).encode())
        receipt['intent_sha256']=intent_digest(receipt)
        path.write_text(json.dumps(state));before=self.files()
        self.cli('sync',expected=2);self.assertEqual(before,self.files())
