"""28.04 actual publication, exact retries, cooperating writers and recovery."""
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import FrozenInstanceError
import json
import multiprocessing
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from queuetie.api import ApiError, BulkResult, Project
from queuetie.operations import change_state
from queuetie.sequence_transfer_state import intent_digest
from queuetie.state_storage import decode_state, dumps_state
from queuetie.storage import atomic_write, state_lock
from queuetie.tracker import Tracker
import test_bulk_preview as preview_support
from test_bulk_preview import CASES, request, edit, delivery, files

ROOT = Path(__file__).resolve().parents[1]


def writer(root, raw, revision, pipe, *, pause=False):
    @contextmanager
    def lock(root):
        pipe.send(('paused',))
        assert pipe.poll(30) and pipe.recv() == 'release'
        with state_lock(root) as held: yield held
    patch = mock.patch('queuetie.storage.state_lock', side_effect=lock) if pause else mock.patch.dict(os.environ,{})
    try:
        with patch:
            value = Project(Path(root)).apply(raw, expected_revision=revision)
        pipe.send(('written',value.data))
    except BaseException as error:
        pipe.send(('error',getattr(error,'code',None),getattr(error,'details',{}),str(error)))
    finally: pipe.close()


class BulkPublicationTests(unittest.TestCase):
    setUp = preview_support.BulkPreviewTests.setUp

    def apply(self, raw):
        preview = self.project.preview(raw)
        return self.project.apply(raw, expected_revision=preview.revision)

    def approve(self, raw):
        raw = deepcopy(raw)
        preview = self.project.preview(raw)
        next(r for r in raw['operations'] if r['kind']=='delivery')['request']['actions'] = preview.required_actions
        return raw

    def check(self):
        return self.project.capture().check(generated=True,strict_evidence=True)

    def test_frozen_mixed_workflow_publishes_once_and_retry_retains_allocation(self):
        raw = deepcopy(CASES['mixed_forward_create_edit_sequence_delivery']['request'])
        original, captured = deepcopy(raw), self.project.capture()
        journal = (self.root/'DONE.md').read_bytes()
        source = (self.root/'TASKS.md').read_bytes()
        writes = []
        def write(path,text):
            writes.append(path.name)
            if path.name=='TASKS.md':
                self.assertIn('01.03',text); self.assertIn('01.04',text)
                self.assertIn('task:01.04:completion',text)
            atomic_write(path,text)
        preview = self.project.preview(raw)
        with mock.patch('queuetie.operations.atomic_write',side_effect=write):
            result = self.project.apply(raw,expected_revision=preview.revision)
        self.assertIsInstance(result,BulkResult)
        self.assertEqual(writes,['task-state.json','TASKS.md','task-state.json','TODO.md'])
        self.assertEqual(result.created_ids,{'parser':'01.03','emitter':'01.04'})
        self.assertEqual(result.publication,'complete');self.assertTrue(result.changed)
        self.assertEqual(raw,original);self.assertEqual(captured.status('01.01').data['priority'],100)
        self.assertEqual((self.root/'DONE.md').read_bytes(),journal)
        self.assertNotEqual((self.root/'TASKS.md').read_bytes(),source)
        self.assertEqual(self.project.capture().sequence_status('build').data['items'],['01.04','01.03','G42.1'])
        result.created_ids.clear();result.data.clear()
        self.assertEqual(result.to_dict()['created_ids'],preview.created_ids)
        with self.assertRaises(FrozenInstanceError): result.changed=False
        before = files(self.root)
        with (mock.patch('queuetie.bulk_publication.prepare',side_effect=AssertionError('retry reproposed')),
              mock.patch('queuetie.model_validation.ModelAuthoringValidation.__call__',side_effect=AssertionError('retry validated'))):
            retry = self.project.apply(raw,expected_revision='b'*64)
        self.assertTrue(retry.already_applied);self.assertFalse(retry.changed)
        self.assertEqual(retry.data['operation_id'],result.data['operation_id'])
        self.assertEqual(files(self.root),before);self.check()
        with mock.patch('queuetie.model_validation.ModelAuthoringValidation.__call__',side_effect=AssertionError('retry preview validated')):
            settled=self.project.preview(raw)
        self.assertEqual(settled.created_ids,result.created_ids);self.assertTrue(settled.data['already_applied'])
        self.assertEqual(settled.data['files'],[])

    def test_final_only_edge_reversal_and_invalid_missing_or_extra_consent_are_atomic(self):
        self.project.command('edit_task',dict(ident='01.02',changes={'requires':['01.01']}))
        self.apply(CASES['atomic_edge_reversal']['request'])
        self.assertEqual(self.project.capture().status('01.01').data['metadata']['requires'],['01.02'])
        for name in ('combined_cycle_refused','missing_consent_apply','extra_consent_apply'):
            raw = deepcopy(CASES[name]['request']); raw['request_id']=name
            before=files(self.root)
            with self.subTest(case=name),self.assertRaises(ApiError):
                self.project.apply(raw,expected_revision='a'*64)
            self.assertEqual(files(self.root),before)
        # A current incomplete review still cannot publish any member edit.
        raw=request(edit('01.02',title='Must not publish'),delivery({'milestones':{'red':{'items':['01.01','01.02']}}}))
        preview=self.project.preview(raw)
        self.assertFalse(preview.can_apply)
        before=files(self.root)
        with self.assertRaises(ApiError) as caught:self.project.apply(raw,expected_revision=preview.revision)
        self.assertEqual(caught.exception.reason,'reconciliation_required');self.assertEqual(files(self.root),before)

    def test_noop_reserves_nothing_and_never_repairs_stale_views_or_creates_a_lock(self):
        raw=request(edit('compiler',priority=100))
        preview=self.project.preview(raw)
        (self.root/'.task-state.lock').unlink()
        before=files(self.root)
        with mock.patch('queuetie.storage.state_lock',side_effect=AssertionError('no-op locked')):
            result=self.project.apply(raw,expected_revision=preview.revision)
        self.assertFalse(result.changed);self.assertFalse(result.already_applied)
        self.assertEqual(result.publication,'not-started');self.assertIsNone(result.data['operation_id'])
        self.assertEqual(files(self.root),before)
        atomic_write(self.root/'TODO.md','Stale view\n')
        preview=self.project.preview(raw);before=files(self.root)
        schema=Tracker(self.root).state['schema']
        self.project.apply(raw,expected_revision=preview.revision)
        self.assertEqual(files(self.root),before)
        self.assertEqual(Tracker(self.root).state['schema'],schema)  # a no-op never upgrades

    def test_key_namespace_normalized_aliases_order_and_later_claims(self):
        raw=request(edit('compiler',priority=9),edit('01.02',title='Per-item'),key='key:edit')
        first=self.apply(raw)
        same=deepcopy(raw);same['operations'][0]['target']='01.01'
        retry=self.project.apply(same,expected_revision='0'*64)
        self.assertEqual(first.data['operation_id'],retry.data['operation_id'])
        for changed in (request(*reversed(raw['operations']),key=raw['request_id']),
                        request(edit('01.01',priority=8),key=raw['request_id'])):
            before=files(self.root)
            with self.assertRaises(ApiError) as caught:self.project.apply(changed,expected_revision='0'*64)
            self.assertEqual(caught.exception.reason,'request_id_conflict');self.assertEqual(files(self.root),before)
        # Native notes share the namespace in both directions and do not
        # invalidate an otherwise retained bulk result.
        with self.assertRaises(ApiError):self.project.command('note_task',dict(ident='01.01',message='Conflict',request_id=raw['request_id']))
        self.project.command('note_task',dict(ident='01.02',message='Retain note',request_id='key:note'))
        self.assertTrue(self.project.apply(raw,expected_revision='0'*64).already_applied)
        with self.assertRaises(ApiError) as caught:self.project.apply(request(edit('01.01',priority=3),key='key:note'),expected_revision='0'*64)
        self.assertEqual(caught.exception.reason,'request_id_conflict')
        self.project.command('done_task',dict(ident='01.02',message='Retain real completion'))
        before=files(self.root)
        with self.assertRaises(ApiError) as caught:self.project.apply(raw,expected_revision='0'*64)
        self.assertEqual(caught.exception.reason,'stale_retry');self.assertEqual(files(self.root),before)

    def test_settled_attachments_keep_digests_and_retry_reasons(self):
        from queuetie import bulk_state
        from queuetie.claim_state import hash_data
        from queuetie.removal import remove_tasks
        for stored in ('version 2', 'settled version 1'):
            with self.subTest(stored=stored):
                self.setUp()
                raw=request(edit('01.02',title='Bulk title'),key='settle:'+stored.replace(' ','-'))
                if stored=='version 2':
                    self.apply(raw)
                else:  # as queuetie wrote settled events before 43.08
                    with mock.patch.object(bulk_state,'settle'):self.apply(raw)
                    stored_bulk=json.loads(Tracker(self.root).config.state.read_bytes())['sequence_transfers'][0]['bulk']
                    self.assertEqual(stored_bulk['version'],1)
                settled=Tracker(self.root).state['sequence_transfers'][0]['bulk']
                self.assertEqual((settled['version'],settled['request_sha256'],settled['intent']),
                                 (2,hash_data(raw),settled['intent']))
                self.assertEqual(settled['summary'],dict(counts={'edit':1},edited=['01.02'],sequences=[],delivery=[]))
                self.assertNotIn('request',settled)
                retry=self.project.apply(raw,expected_revision='0'*64)
                self.assertTrue(retry.already_applied);self.assertEqual(retry.data['operations'],raw['operations'])
                remove_tasks(self.root,['01.02'])
                written=json.loads(Tracker(self.root).config.state.read_bytes())['sequence_transfers'][0]['bulk']
                self.assertEqual(written['version'],2)  # any write persists the settled form
                for changed,reason in ((raw,'stale_retry'),
                                       (request(edit('01.02',title='Other title'),key=raw['request_id']),'request_id_conflict')):
                    before=files(self.root)
                    with self.assertRaises(ApiError) as caught:self.project.apply(changed,expected_revision='0'*64)
                    self.assertEqual(caught.exception.reason,reason);self.assertEqual(files(self.root),before)

    def test_malformed_settled_attachments_are_refused(self):
        from queuetie import bulk_state
        from queuetie.errors import TaskError
        raw=request(edit('01.02',title='Bulk title'),key='settle:malformed')
        with mock.patch.object(bulk_state,'settle'):self.apply(raw)
        path=Tracker(self.root).config.state
        original=decode_state(path.read_bytes(),'state')
        settled=bulk_state.summarize(original['sequence_transfers'][0]['bulk'])
        def corrupt(change):
            value=deepcopy(original);bulk=deepcopy(settled);change(bulk);value['sequence_transfers'][0]['bulk']=bulk
            return value
        cases=[lambda b:b.pop('request_sha256'), lambda b:b.update(request_sha256='0'*63),
               lambda b:b['summary']['counts'].update(edit=2), lambda b:b['summary'].update(edited=[3]),
               lambda b:b['summary'].update(delivery=[0]), lambda b:b['summary']['counts'].update(create=1),
               lambda b:b.update(request_id='other'), lambda b:b.update(version=3), lambda b:b.update(request={})]
        for change in cases:
            with self.subTest(change=change):
                atomic_write(path,dumps_state(corrupt(change)))
                with self.assertRaises(TaskError):Tracker(self.root)
        legacy=deepcopy(original);legacy['sequence_transfers'][0]['request_id']='forged'
        atomic_write(path,dumps_state(legacy))
        with self.assertRaises(TaskError):Tracker(self.root)

    def test_stale_allocation_policy_alias_configuration_and_source_publish_nothing(self):
        changes = [lambda:self.project.command('add_task',dict(title='Competing allocation')),
            lambda:self.project.command('edit_task',dict(ident='01.01',changes={'aliases':['replacement']})),
            lambda:atomic_write(self.root/'queuetie.toml',(self.root/'queuetie.toml').read_text()+'\n# changed configuration\n'),
            lambda:self.project.command('edit_task',dict(ident='01.02',changes={'description':'Unrelated source preserved'}))]
        for index,change in enumerate(changes):
            raw=request(dict(kind='create',ref='a',title='Allocated'),key='stale:'+str(index))
            preview=self.project.preview(raw);change();before=files(self.root)
            with self.subTest(change=index),self.assertRaises(ApiError) as caught:
                self.project.apply(raw,expected_revision=preview.revision)
            self.assertEqual(caught.exception.reason,'stale_revision');self.assertEqual(caught.exception.publication,'not-started')
            self.assertEqual(files(self.root),before)
        raw=request(edit('01.01',priority=4),key='policy')
        preview=self.project.preview(raw);before=files(self.root)
        with self.assertRaises(ApiError):Project(self.root,include_optional=True).apply(raw,expected_revision=preview.revision)
        self.assertEqual(files(self.root),before)

    def test_new_gate_and_joint_unit_have_native_delivery_context_and_exact_retry(self):
        raw=request(dict(kind='create',ref='gate',id='G45.1',title='Future scope'),
            dict(kind='create',ref='a',title='A',unit='pair'),dict(kind='create',ref='b',title='B',unit='pair'),
            delivery({'milestones':{'future':{'title':'Future','items':['$a','$b'],'gate':'$gate'}},'convert_gates':['$gate']}))
        raw=self.approve(raw);value=self.apply(raw);self.check()
        event=Tracker(self.root).state['sequence_transfers'][0]
        self.assertEqual(event['composition']['cycle_context']['G45.1']['completion_count'],0)
        self.assertIsNone(event['composition']['actions']['acknowledge_gates']['G45.1']['before'])
        self.assertTrue(self.project.apply(raw,expected_revision=value.revision).already_applied)

    def boundary_world(self):
        from test_milestone_reorganization_publication import MilestoneReorganizationPublicationTests
        support=MilestoneReorganizationPublicationTests();support.setUp();self.addCleanup(support.doCleanups)
        native=support.fixture();native.pop('request_id')
        self.root=support.root.resolve();self.project=Project(self.root)
        raw=request(edit('09.01',title='Different ordinary value'),
                    dict(kind='create',ref='extra',title='Inserted café',description='Retain 雪.'),
                    dict(kind='delivery',request=native),key='bulk:boundary')
        return self.approve(raw)

    def interrupt(self, raw, revision, step, after=False):
        calls=[]
        def write(path,text):
            calls.append(path)
            if len(calls)==step and not after:raise OSError('injected before replace')
            atomic_write(path,text)
            if len(calls)==step and after:raise OSError('injected after replace')
        with mock.patch('queuetie.operations.atomic_write',side_effect=write), self.assertRaises(ApiError) as caught:
            self.project.apply(raw,expected_revision=revision)
        self.assertEqual(len(calls),step)
        return caught.exception

    def test_pending_version_one_bulk_delivery_recovers_as_version_one(self):
        from queuetie import milestone_reorganization as module
        original=module.review
        raw=self.boundary_world();path=Tracker(self.root).config.state
        # Review and apply as queuetie did before 43.02, then recover with today's code.
        with mock.patch.object(module,'review',lambda *a,version=1,**k: original(*a,version=version,**k)):
            preview=self.project.preview(raw)
            self.interrupt(raw,preview.revision,2,after=True)
        pending=decode_state(path.read_bytes(),'state')['pending_transfer']
        self.assertEqual(pending['event']['composition']['delivery']['version'],1)
        change_state(self.root,'sync')
        event=Tracker(self.root).state['sequence_transfers'][0]
        # Recovered exactly as written, then settled: only its attachment is summarized (43.08).
        from queuetie.bulk_state import summarize
        self.assertEqual(event,{**pending['event'],'bulk':summarize(pending['event']['bulk'])})
        self.assertEqual(event['composition']['version'],2)
        self.check()

    def test_every_publication_boundary_recovers_native_children_once(self):
        original_root,original_project=self.root,self.project
        try:
            for step in range(1,7):
                for after in (False,True):
                    with self.subTest(step=step,after=after):
                        raw=self.boundary_world();preview=self.project.preview(raw);before=Tracker(self.root)
                        journal=before.config.done.read_bytes()
                        error=self.interrupt(raw,preview.revision,step,after)
                        expected=('not-started' if step==1 and not after else
                                  'intent-recorded' if step==1 or step==2 and not after else 'authoritative')
                        self.assertEqual(error.publication,expected)
                        self.assertEqual(error.code,'io_error')
                        if step<=3 and not (step==3 and after):
                            self.project.apply(raw,expected_revision=preview.revision)
                        else:
                            self.project.command('sync')
                        self.project.command('sync');self.check()
                        final=Tracker(self.root);event=final.state['sequence_transfers'][0]
                        self.assertEqual(len(final.state['sequence_transfers']),1)
                        self.assertEqual(final.state['planning_events'],[event['composition']['planning_event']])
                        self.assertEqual(final.state['lifecycle'][-1],event['composition']['correction_event'])
                        self.assertEqual(final.state['completions'],before.state['completions'])
                        self.assertEqual(final.config.done.read_bytes(),journal)
                        self.assertEqual(final.tasks['01.02'].disposition,'unplanned')
                        self.assertEqual(final.tasks['01.03'].description,'Retain 雪.')
                        self.assertEqual(final.config.tasks.stat().st_mode & 0o777,0o640)
                        self.assertIn(b'\r\n',final.config.tasks.read_bytes())
                        self.assertIsNone(final.state['current']);self.assertFalse(final.state['deferrals'])
                        snapshot=files(self.root);retry=self.project.apply(raw,expected_revision='b'*64)
                        self.assertTrue(retry.already_applied);self.assertEqual(snapshot,files(self.root))
        finally:self.root,self.project=original_root,original_project

    def test_pending_refuses_other_intent_changed_inputs_and_resigned_forged_edits(self):
        raw=self.boundary_world();preview=self.project.preview(raw);config=Tracker(self.root).config
        self.interrupt(raw,preview.revision,2)
        before=files(self.root)
        for action in (self.project.capture,lambda:self.project.preview(raw),
            lambda:self.project.apply(request(edit('09.01',priority=3),key='other'),expected_revision=preview.revision),
            lambda:self.project.command('edit_task',dict(ident='09.01',changes={'priority':3}))):
            with self.assertRaises(ApiError) as caught:action()
            self.assertEqual(caught.exception.code,'recovery_pending');self.assertEqual(files(self.root),before)
        with self.assertRaises(ApiError):self.project.apply(raw,expected_revision='0'*64)
        original=config.state.read_bytes();state=decode_state(original,'state');pending=state['pending_transfer']
        self.assertEqual(pending['schema'],3)
        source=config.tasks.read_bytes();offset=source.decode().index('Preserved prose.')
        pending['edits'].append(dict(start=offset,before='Preserved prose.',after='Forged narrative.'))
        pending['edits'].sort(key=lambda e:e['start']);pending['intent_sha256']=intent_digest(pending)
        atomic_write(config.state,dumps_state(state));forged=files(self.root)
        with self.assertRaises(ApiError):self.project.command('sync')
        self.assertEqual(files(self.root),forged)
        atomic_write(config.state,original.decode())
        atomic_write(config.tasks,source.decode().replace('Preserved prose.','Concurrent source change.'))
        before=files(self.root)
        with self.assertRaises(ApiError):self.project.command('sync')
        self.assertEqual(files(self.root),before)
        atomic_write(config.tasks,source.decode());self.project.command('sync');self.check()

    def test_settled_retry_does_not_repair_views_or_reapply_fields_after_later_work(self):
        raw=request(edit('01.01',title='Changed title'));preview=self.project.preview(raw)
        self.interrupt(raw,preview.revision,4)
        before=files(self.root)
        retry=self.project.apply(raw,expected_revision=preview.revision)
        self.assertTrue(retry.already_applied)
        self.assertEqual(retry.publication,'authoritative');self.assertEqual(retry.recovery,'sync')
        self.assertEqual(retry.data['stale_views'],['TODO.md'])
        self.assertEqual(files(self.root),before)
        self.project.command('sync');self.check()
        self.project.command('edit_task',dict(ident='01.01',changes={'priority':7}))
        before=files(self.root)
        with self.assertRaises(ApiError) as caught:self.project.apply(raw,expected_revision=preview.revision)
        self.assertEqual(caught.exception.reason,'stale_retry');self.assertEqual(files(self.root),before)

    def start_writer(self,raw,revision,**options):
        context=multiprocessing.get_context('spawn');parent,child=context.Pipe()
        process=context.Process(target=writer,args=(self.root,raw,revision,child),kwargs=options)
        process.start();child.close()
        def clean():
            process.join(5)
            if process.is_alive():process.kill();process.join(5)
            parent.close()
        self.addCleanup(clean)
        return process,parent

    def receive(self,pipe):
        self.assertTrue(pipe.poll(30),'writer did not reach barrier')
        return pipe.recv()

    def test_real_cli_writer_between_capture_and_lock_wins_without_lost_source(self):
        raw=request(edit('01.01',priority=6));preview=self.project.preview(raw)
        process,pipe=self.start_writer(raw,preview.revision,pause=True)
        self.assertEqual(self.receive(pipe),('paused',))
        cli=subprocess.run([sys.executable,'-B','-m','queuetie','edit','01.02','--title','CLI source retained'],
            cwd=self.root,env=dict(os.environ,PYTHONPATH=str(ROOT/'src')),capture_output=True,text=True,timeout=30)
        self.assertEqual(cli.returncode,0,cli.stdout+cli.stderr)
        before=files(self.root);pipe.send('release');answer=self.receive(pipe)
        self.assertEqual(answer[0],'error',answer);self.assertEqual(answer[2]['reason'],'stale_revision')
        process.join(5);self.assertEqual(process.exitcode,0);self.assertEqual(files(self.root),before)

    def test_competing_python_writers_share_one_event_and_allocation(self):
        raw=deepcopy(CASES['mixed_forward_create_edit_sequence_delivery']['request']);preview=self.project.preview(raw)
        first,pipe=self.start_writer(raw,preview.revision,pause=True)
        self.assertEqual(self.receive(pipe),('paused',))
        second=self.apply(raw);pipe.send('release');answer=self.receive(pipe)
        self.assertEqual(answer[0],'written',answer);self.assertTrue(answer[1]['already_applied'])
        self.assertEqual(answer[1]['operation_id'],second.data['operation_id'])
        first.join(5);self.assertEqual(first.exitcode,0)
        self.assertEqual(len(Tracker(self.root).state['sequence_transfers']),1);self.check()

    def test_native_completion_becomes_pending_while_bulk_writer_waits(self):
        raw=request(edit('01.01',priority=8));preview=self.project.preview(raw)
        process,pipe=self.start_writer(raw,preview.revision,pause=True)
        self.assertEqual(self.receive(pipe),('paused',))
        def interrupt(path,text):
            atomic_write(path,text)
            if path.name=='DONE.md':raise OSError('native completion after journal')
        with mock.patch('queuetie.operations.atomic_write',side_effect=interrupt):
            with self.assertRaises(ApiError):self.project.command('done_task',dict(ident='01.02',message='Retained native evidence'))
        before=files(self.root);pipe.send('release');answer=self.receive(pipe)
        self.assertEqual(answer[0],'error',answer);self.assertEqual(answer[1],'recovery_pending')
        self.assertEqual(files(self.root),before);process.join(5);self.assertEqual(process.exitcode,0)
        self.project.command('sync');self.check()
        self.assertFalse(Tracker(self.root).state.get('sequence_transfers'))
        self.assertEqual(self.project.capture().status('01.01').data['priority'],100)

    def test_rebound_alias_and_canonical_spellings_keep_original_retry_identity(self):
        raw=request(edit('compiler',aliases=[]),edit('01.02',aliases=['compiler']),
            dict(kind='create',ref='new',title='Captured binding',requires=['compiler']))
        first=self.apply(raw)
        self.assertEqual(self.project.capture().status('compiler').data['task'],'01.02')
        self.assertEqual(self.project.capture().status('01.03').data['metadata']['requires'],['01.01'])
        same=deepcopy(raw);same['operations'][0]['target']='01.01';same['operations'][2]['requires']=['01.01']
        before=files(self.root)
        for replay in (raw,same):
            retry=self.project.apply(replay,expected_revision='0'*64)
            self.assertTrue(retry.already_applied);self.assertEqual(retry.created_ids,first.created_ids)
            self.assertEqual(retry.data['operation_id'],first.data['operation_id'])
        self.assertEqual(files(self.root),before);self.check()

    def test_ordinary_sequence_edit_and_removal_recover_localized_deletion(self):
        raw=request(dict(kind='sequence',operation='remove',id='ungated',fields={}),
            dict(kind='sequence',operation='edit',id='build',fields={'title':'Renamed execution'}),
            dict(kind='create',ref='new',title='Explicit append',in_milestone='red'),
            edit('01.02',description='Different ordinary value'),key='ordinary:sequence')
        preview=self.project.preview(raw);self.assertTrue(preview.can_apply)
        before=Tracker(self.root);journal=before.config.done.read_bytes()
        self.interrupt(raw,preview.revision,2,after=True)
        pending=decode_state(before.config.state.read_bytes(),'state')['pending_transfer']
        self.assertTrue(any(not row['after'] and row['before'] for row in pending['edits']))
        self.project.command('sync');after=Tracker(self.root)
        self.assertNotIn('ungated',after.sequences);self.assertEqual(after.sequences['build'].title,'Renamed execution')
        self.assertEqual(after.milestones['red'].items,('01.01','01.03'))
        self.assertEqual(after.config.done.read_bytes(),journal)
        self.assertTrue(self.project.apply(raw,expected_revision=preview.revision).already_applied);self.check()

    def test_model_validation_is_fresh_unlocked_and_skipped_for_settled_retry(self):
        from queuetie.model_validation import ModelAuthoringValidation
        pair=dict(provider='future_bulk_fixture',spec='Opaque raw spec')
        raw=request(edit('01.01',model_override=pair),model_validation='skip')
        preview=self.project.preview(raw);original=ModelAuthoringValidation.__call__;calls=[]
        def validate(validator,proposal):
            import fcntl
            with (self.root/'.task-state.lock').open('rb') as lock:
                fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
                fcntl.flock(lock,fcntl.LOCK_UN)
            calls.append(proposal)
            return original(validator,proposal)
        with mock.patch.object(ModelAuthoringValidation,'__call__',validate):
            result=self.project.apply(raw,expected_revision=preview.revision)
        self.assertEqual(len(calls),1);self.assertEqual(result.data['model_validation']['policy'],'skip')
        state=Tracker(self.root).state
        self.assertNotIn('model_validation',state['sequence_transfers'][0]['bulk'])
        # The settled attachment keeps digests; the submitted value is in the catalogue (43.08).
        from queuetie.claim_state import hash_data
        settled=state['sequence_transfers'][0]['bulk']
        self.assertEqual((settled['version'],settled['request_sha256']),(2,hash_data(raw)))
        self.assertEqual(Tracker(self.root).tasks['01.01'].metadata['model_override'],pair)
        with mock.patch.object(ModelAuthoringValidation,'__call__',side_effect=AssertionError('retry invoked provider')):
            self.assertTrue(self.project.apply(raw,expected_revision='b'*64).already_applied)
        # A fresh same-value key validates, but stores no receipt for a true no-op.
        fresh=deepcopy(raw);fresh['request_id']='fresh-pair'
        with mock.patch.object(ModelAuthoringValidation,'__call__',validate):self.apply(fresh)
        self.assertEqual(len(calls),3)

    def test_actual_model_policy_rejection_and_late_user_authority_change_publish_nothing(self):
        from queuetie.sequence_transfer_operations import _build
        home=self.root.parent/'isolated-home';home.mkdir(mode=0o700)
        config=self.root/'queuetie.toml'
        atomic_write(config,config.read_text()+'\n[providers.discovery]\ninclude_user = false\ninclude_entry_points = false\n')
        self.project.command('sync')
        with mock.patch.dict(os.environ,dict(HOME=str(home),XDG_CONFIG_HOME=str(home/'config'),XDG_STATE_HOME=str(home/'state'))):
            raw=request(dict(kind='create',ref='new',title='No partial creation'),
                edit('01.01',model_override={'provider':'absent_bulk_writer_fixture','spec':'raw'}),model_validation='required')
            before=files(self.root)
            with self.assertRaises(ApiError) as caught:self.project.apply(raw,expected_revision='0'*64)
            self.assertEqual(caught.exception.code,'model_validation_failed');self.assertEqual(files(self.root),before)
            raw['model_validation']='auto'
            user=home/'config/queuetie/queuetie.toml';user.parent.mkdir(parents=True,mode=0o700)
            preview=self.project.preview(raw)
            # Keep the reviewed absence current until the actual final build.
            def build(*args,**kwargs):
                value=_build(*args,**kwargs)
                user.write_text('# Newly changed user authority\n',encoding='utf-8')
                return value
            with mock.patch('queuetie.sequence_transfer_operations._build',side_effect=build):
                with self.assertRaises(ApiError) as caught:self.project.apply(raw,expected_revision=preview.revision)
            self.assertEqual(caught.exception.reason,'validation_changed')
            self.assertEqual(caught.exception.publication,'not-started');self.assertEqual(files(self.root),before)
            user.unlink();preview=self.project.preview(raw)
            result=self.project.apply(raw,expected_revision=preview.revision)
            self.assertEqual(result.data['model_validation']['results'][0]['model_resolution']['status'],'unvalidated')
            # History stores raw intent and the observation fingerprint, never
            # resolved descriptions, authority handles or a provider cache.
            event=Tracker(self.root).state['sequence_transfers'][0]
            self.assertNotIn('model_validation',event['bulk']);self.check()

    def test_validation_can_cooperate_with_native_writer_and_race_is_rejected(self):
        from queuetie.model_validation import ModelAuthoringValidation
        from queuetie.operations import edit_task
        raw=request(edit('01.01',model_override={'provider':'fixture','spec':'raw'}),model_validation='skip')
        preview=self.project.preview(raw);original=ModelAuthoringValidation.__call__
        def validate(validator,proposal):
            edit_task(self.root,'01.02',changes={'description':'Native writer during validation'})
            return original(validator,proposal)
        with mock.patch.object(ModelAuthoringValidation,'__call__',validate):
            with self.assertRaises(ApiError) as caught:self.project.apply(raw,expected_revision=preview.revision)
        self.assertEqual(caught.exception.reason,'stale_revision')
        self.assertEqual(self.project.capture().status('01.02').data['description'],'Native writer during validation')
        self.assertIsNone(self.project.capture().status('01.01').data['model_override'])
        self.assertFalse(Tracker(self.root).state.get('sequence_transfers'))

    def test_provider_free_model_free_clear_skip_and_recovery(self):
        real_import=__import__
        def guard(name,globals=None,locals=None,fromlist=(),level=0):
            package=(globals or {}).get('__package__','')
            resolved=package.rsplit('.',level-1)[0]+'.'+name if level else name
            if resolved.startswith(('queuetie.provider_discovery','queuetie.provider_resolution','queuetie.provider_worker')):
                raise AssertionError('bulk writer loaded a provider')
            return real_import(name,globals,locals,fromlist,level)
        with mock.patch('builtins.__import__',side_effect=guard):
            with self.assertRaises(AssertionError):__import__('provider_resolution',{'__package__':'queuetie'},None,(),1)
            self.apply(request(edit('01.01',priority=7),key='free:edit'))
            self.apply(request(edit('01.01',model_override={'provider':'missing','spec':'raw'}),key='free:skip',model_validation='skip'))
            self.apply(request(edit('01.01',model_override=None),key='free:clear'))
            raw=request(dict(kind='create',ref='new',title='Recover allocation'),
                edit('01.01',model_override={'provider':'missing','spec':'recovered raw'}),
                key='free:recover',model_validation='skip')
            preview=self.project.preview(raw);self.interrupt(raw,preview.revision,2)
            with mock.patch('queuetie.model_validation.ModelAuthoringValidation.__call__',side_effect=AssertionError('recovery validated')):
                recovered=self.project.apply(raw,expected_revision=preview.revision)
            self.assertTrue(recovered.data['recovered']);self.assertEqual(recovered.created_ids,{'new':'01.03'})
            self.check()

    def test_documented_mixed_script_uses_supported_api(self):
        document=(ROOT/'docs/BULK-PUBLICATION.md').read_text(encoding='utf-8')
        code,=re.findall(r'^```python\n(.*?)^```',document,re.M|re.S)
        exec(compile(code,'docs/BULK-PUBLICATION.md','exec'),{})

    def test_bounded_apply_does_not_reload_render_or_publish_per_row(self):
        from queuetie.allocation import reserved_ids
        from queuetie.bulk import _render
        raw=request(*(dict(kind='create',ref='n'+str(i),title='Task '+str(i)) for i in range(1000)),key='bounded:apply')
        preview=self.project.preview(raw);writes=[]
        def write(path,text):writes.append(path.name);atomic_write(path,text)
        with (mock.patch('queuetie.allocation.reserved_ids',wraps=reserved_ids) as scans,
              mock.patch('queuetie.bulk._render',wraps=_render) as renders,
              mock.patch('queuetie.operations.atomic_write',side_effect=write)):
            result=self.project.apply(raw,expected_revision=preview.revision)
        self.assertEqual(len(result.created_ids),1000)
        # Optimistic preparation, locked revalidation and native recovery each
        # work on a whole generation, independently of the number of rows.
        self.assertLessEqual(scans.call_count,3);self.assertLessEqual(renders.call_count,3)
        self.assertEqual(writes.count('TASKS.md'),1)
        self.assertEqual(len(Tracker(self.root).state['sequence_transfers']),1)
        self.check()

    def test_apply_admits_exact_data_and_revision_before_project_work(self):
        valid=request(edit('01.01',priority=4))
        for revision in (None,True,'a'*63,'A'*64):
            with self.subTest(revision=revision),mock.patch('queuetie.api.Tracker',side_effect=AssertionError('invalid revision read project')):
                with self.assertRaises(ApiError) as caught:self.project.apply(valid,expected_revision=revision)
                self.assertEqual(caught.exception.code,'invalid_arguments')
        for raw in (dict(valid,unknown=True),request(edit('01.01',priority=True)),request(dict(kind='complete',target='01.01'))):
            with mock.patch('queuetie.api.Tracker',side_effect=AssertionError('invalid request read project')):
                with self.assertRaises(ApiError) as caught:self.project.apply(raw,expected_revision='a'*64)
                self.assertEqual(caught.exception.code,'invalid_arguments')


if __name__=='__main__':unittest.main()
