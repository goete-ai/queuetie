"""Native CLI, writer races and every delivery transaction boundary."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import json
import multiprocessing
from pathlib import Path
import tempfile
from unittest import mock

import test_milestone_reorganization as support
from test_product import ProductCase
from test_sequence_transfer_barriers import paused_writer
from disposition_storage_support import managed, PATHS
from queuetie.errors import TaskError
from queuetie.milestone_reorganization import reorganize_milestones
from queuetie.operations import change_state, done_task, edit_task
from queuetie.sequence_transfer_state import intent_digest
from queuetie.state_storage import decode_state, dumps_state
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker
from queuetie.validation import check_project


class MilestoneReorganizationPublicationTests(ProductCase):
    world = support.MilestoneReorganizationTests.world
    transfer = support.MilestoneReorganizationTests.transfer
    approve = support.MilestoneReorganizationTests.approve
    apply = support.MilestoneReorganizationTests.apply

    def fixture(self):
        self.world(paths=PATHS)
        done_task(self.root,'01.02',message='Retain original implementation.')
        change_state(self.root,'defer',ident='01.01',reason='Retain cancelled wait.',indefinite=True)
        tracker=Tracker(self.root)
        atomic_write(tracker.config.config_file,tracker.config.raw.decode()+'\n[views]\npending="Pending.md"\ncompleted="Complete.md"\n')
        atomic_write(tracker.config.tasks,tracker.catalogue_text.replace('\n','\r\n'))
        tracker.config.tasks.chmod(0o640)
        change_state(self.root,'sync')
        raw=support.request(dict(milestones={'red':{'items':[]}},obligations=[
            dict(gate=g,prerequisite=i,withdrawal={'reason':'Withdraw this delivery commitment','commitment':True})
            for g in ('G42.1','G44.1') for i in ('01.01','01.02')]),
            planning={'targets':['01.01','01.02'],'disposition':'unplanned','reason':'Withdraw implementation commitment'},
            request_id='delivery:boundary')
        return self.approve(raw)

    def interrupt(self,raw,step,after=False):
        counter=0
        def write(path,text):
            nonlocal counter
            counter+=1
            if counter==step and not after: raise OSError('boundary')
            atomic_write(path,text)
            if counter==step and after: raise OSError('boundary')
        with mock.patch('queuetie.operations.atomic_write',side_effect=write):
            with self.assertRaises(OSError): reorganize_milestones(self.root,raw)
        self.assertEqual(counter,step)

    def test_every_publication_boundary_recovers_once_with_native_children(self):
        original_root=self.root
        try:
            for step in range(1,7):
                for after_write in (False,True):
                    with self.subTest(step=step,after=after_write), tempfile.TemporaryDirectory() as folder:
                        self.root=Path(folder); raw=self.fixture(); before=Tracker(self.root)
                        journal=before.config.done.read_bytes()
                        self.interrupt(raw,step,after_write)
                        if step==1 and not after_write:
                            self.assertFalse(Tracker(self.root).state.get('sequence_transfers'))
                            reorganize_milestones(self.root,raw)
                        elif after_write:
                            change_state(self.root,'sync')
                        else:
                            reorganize_milestones(self.root,raw)
                        # Settled retries deliberately leave derived view repair to sync.
                        change_state(self.root,'sync')
                        tracker=Tracker(self.root)
                        self.assertEqual(len(tracker.state['sequence_transfers']),1)
                        self.assertEqual(len(tracker.state['planning_events']),1)
                        event=tracker.state['sequence_transfers'][0]
                        self.assertEqual(tracker.state['planning_events'][0],event['composition']['planning_event'])
                        self.assertEqual(tracker.state['lifecycle'][-1],event['composition']['correction_event'])
                        self.assertEqual(tracker.state['completions'],before.state['completions'])
                        self.assertEqual(tracker.config.done.read_bytes(),journal)
                        self.assertEqual(tracker.tasks['01.02'].disposition,'unplanned')
                        self.assertEqual(tracker.milestones['red'].items,())
                        self.assertEqual(tracker.config.tasks.stat().st_mode & 0o777,0o640)
                        self.assertIn(b'\r\n',tracker.config.tasks.read_bytes())
                        self.assertIsNone(event['head'])
                        check_project(tracker,generated=True,strict_evidence=True)
                        # Retained delivery evidence is stored compactly; its default task
                        # context and unchanged entries are implied (storage schema 3, 43.07).
                        self.assertEqual(json.loads(tracker.config.state.read_bytes())['planning_evidence']['schema'],3)
                        snapshot=managed(self.root)
                        _,retry=reorganize_milestones(self.root,raw)
                        self.assertTrue(retry['already_applied']);self.assertEqual(snapshot,managed(self.root))
        finally: self.root=original_root

    def test_sync_compacts_expanded_delivery_evidence_without_changing_it(self):
        raw=self.fixture(); reorganize_milestones(self.root,raw)
        path=Tracker(self.root).config.state
        state=decode_state(path.read_bytes(),'state')
        atomic_write(path,json.dumps(state,indent=2,ensure_ascii=False)+'\n')
        Tracker(self.root)  # reads accept expanded evidence and never rewrite it
        self.assertNotIn(b'planning_evidence',path.read_bytes())
        change_state(self.root,'sync')
        self.assertEqual(json.loads(path.read_bytes())['planning_evidence']['schema'],3)
        self.assertEqual(decode_state(path.read_bytes(),'state'),state)
        self.assertEqual(path.read_text(),dumps_state(state))
        check_project(Tracker(self.root),generated=True,strict_evidence=True)

    def version_one(self):
        """Write as queuetie did before 43.02: complete version-1 delivery records."""
        from queuetie import milestone_reorganization as module
        original=module.review
        return mock.patch.object(module,'review',lambda *a,version=1,**k: original(*a,version=version,**k))

    def test_retained_version_one_records_still_validate_inspect_and_retry(self):
        raw=self.fixture()
        with self.version_one(): _,applied=reorganize_milestones(self.root,raw)
        composition=applied['event']['composition']
        self.assertEqual((composition['version'],composition['delivery']['version']),(2,1))
        self.assertNotIn('unchanged',composition['delivery'])
        tracker=Tracker(self.root)
        check_project(tracker,generated=True,strict_evidence=True)
        retained=tracker.state['sequence_transfers'][0]
        self.assertEqual(retained['composition'],composition)
        snapshot=managed(self.root)
        change_state(self.root,'sync')
        self.assertEqual(Tracker(self.root).state['sequence_transfers'][0],retained)
        _,retry=reorganize_milestones(self.root,raw)
        self.assertTrue(retry['already_applied'])
        self.assertEqual(retry['delivery'],composition['delivery'])
        self.assertEqual(snapshot,managed(self.root))

    def test_pending_version_one_receipt_recovers_as_version_one(self):
        for step in (2,3):
            with self.subTest(step=step),tempfile.TemporaryDirectory() as folder:
                original_root=self.root;self.root=Path(folder)
                try:
                    raw=self.fixture(); path=Tracker(self.root).config.state
                    with self.version_one(): self.interrupt(raw,step)
                    pending=decode_state(path.read_bytes(),'state')['pending_transfer']
                    self.assertEqual(pending['event']['composition']['delivery']['version'],1)
                    change_state(self.root,'sync')
                    tracker=Tracker(self.root)
                    event=tracker.state['sequence_transfers'][0]
                    self.assertEqual(event,pending['event'])
                    check_project(tracker,generated=True,strict_evidence=True)
                finally: self.root=original_root

    def test_version_two_records_refuse_unchanged_entries_and_bad_counts(self):
        from queuetie.milestone_reorganization import validate_record
        raw=self.fixture(); reorganize_milestones(self.root,raw)
        tracker=Tracker(self.root); event=tracker.state['sequence_transfers'][0]
        record=event['composition']['delivery']; request=event['request']['delivery']; known=set(tracker.tasks)
        self.assertEqual(record['version'],2)
        validate_record(record,request,known)
        unchanged=next(g for g in tracker.tasks if g.startswith('G') and g not in record['acceptance_closure'])
        forged=deepcopy(record)
        forged['acceptance_closure'][unchanged]=dict(before=[],after=[],gates_before=[],gates_after=[])
        forged['gate_prerequisites'][unchanged]=dict(before=dict(requires=[],after=[]),after=dict(requires=[],after=[]))
        bad_counts=deepcopy(record); bad_counts['unchanged']['gates']=-1
        missing_counts=deepcopy(record); del missing_counts['unchanged']
        kept_hold=deepcopy(record); kept_hold['holds']={'01.01':dict(before={'x':1},after={'x':1})}
        for value in (forged,bad_counts,missing_counts,kept_hold,dict(record,version=3)):
            with self.subTest(value=sorted(set(value)^set(record)) or value.get('version')),self.assertRaises(TaskError):
                validate_record(value,request,known)

    def test_pending_receipt_refuses_changed_review_inputs_and_forged_edits(self):
        raw=self.fixture(); tracker=Tracker(self.root)
        self.interrupt(raw,2)
        before=managed(self.root)
        with self.assertRaises(TaskError): Tracker(self.root)
        with self.assertRaises(TaskError): reorganize_milestones(self.root,raw,expected_revision='0'*64)
        with self.assertRaises(TaskError): edit_task(self.root,'09.01',changes={'title':'Unrelated writer'})
        self.assertEqual(before,managed(self.root))
        state_path=tracker.config.state; original=state_path.read_bytes(); state=decode_state(original,str(state_path))
        pending=state['pending_transfer']; self.assertEqual(pending['schema'],2)
        # Re-signing an arbitrary catalogue edit is not semantic authorization.
        offset=tracker.catalogue_text.index('Preserved prose.')
        pending['edits'].append(dict(start=offset,before='Preserved prose.',after='Forged narrative.'))
        pending['edits'].sort(key=lambda e:e['start'])
        pending['intent_sha256']=intent_digest(pending)
        atomic_write(state_path,dumps_state(state))
        forged=managed(self.root)
        with self.assertRaises(TaskError): change_state(self.root,'sync')
        self.assertEqual(forged,managed(self.root))
        atomic_write(state_path,original.decode())
        source=tracker.config.tasks.read_bytes()
        atomic_write(tracker.config.tasks,source.decode().replace('Preserved prose.','Edited after intent.'))
        with self.assertRaises(TaskError): change_state(self.root,'sync')
        atomic_write(tracker.config.tasks,source.decode()); change_state(self.root,'sync')
        check_project(Tracker(self.root),generated=True,strict_evidence=True)

    def test_native_cli_and_callable_preview_match_and_concurrent_retry_has_one_event(self):
        self.world(complete=True)
        raw=self.approve(self.transfer(request_id='delivery:cli'))
        path=self.root/'proposal.json';path.write_text(json.dumps(raw),encoding='utf-8')
        before=managed(self.root)
        _,called=reorganize_milestones(self.root,raw,dry_run=True)
        native=json.loads(self.cli('move','--request-file',str(path),'--dry-run','--json').stdout)['data']
        self.assertEqual(called,native);self.assertEqual(before,managed(self.root))
        human=self.cli('move','--request-file',str(path),'--dry-run').stdout
        self.assertIn('Milestone reorganization',human)
        self.assertIn('acceptance_closure',human)
        def run(_):
            return self.cli('move','--request-file',str(path),'--expected-revision',called['revision'],'--json')
        with ThreadPoolExecutor(max_workers=3) as pool: results=list(pool.map(run,range(3)))
        self.assertEqual(sum(json.loads(r.stdout)['data']['changed'] for r in results),1)
        tracker=Tracker(self.root)
        self.assertEqual(len(tracker.state['sequence_transfers']),1)
        self.cli('check','--generated','--strict-evidence')

    def test_competing_definition_writer_after_capture_refuses_before_intent(self):
        self.world();raw=self.approve(self.transfer())
        ctx=multiprocessing.get_context('spawn');parent,child=ctx.Pipe()
        process=ctx.Process(target=paused_writer,args=(self.root,child),kwargs={'before_lock':True,'request':raw})
        process.start();child.close()
        try:
            self.assertTrue(parent.poll(30));self.assertEqual(parent.recv(),('paused',))
            edit_task(self.root,'01.02',changes={'description':'Changed while review waited'})
            before=managed(self.root);parent.send('release')
            self.assertTrue(parent.poll(30));answer=parent.recv()
            self.assertEqual(answer[0],'error',answer);self.assertEqual(answer[3]['reason'],'stale_revision')
            process.join(5);self.assertEqual(process.exitcode,0)
            self.assertEqual(before,managed(self.root))
        finally:
            if process.is_alive(): process.kill();process.join(5)
            parent.close()

    def test_new_scope_insertion_recovers_from_published_catalogue(self):
        from queuetie.operations import add_task
        self.world(complete=True);add_task(self.root,'G45.1',title='New historical review')
        raw=self.approve(support.request(dict(milestones={'new':{'title':'New café','description':'Preserve 雪.',
            'items':['01.01'],'gate':'G45.1'}},convert_gates=['G45.1']),request_id='insert:scope'))
        self.interrupt(raw,2,after=True)
        state=decode_state((self.root/'task-state.json').read_bytes(),'state')
        self.assertTrue(any(e['before']=='' for e in state['pending_transfer']['edits']))
        change_state(self.root,'sync')
        after=Tracker(self.root)
        self.assertEqual(after.milestones['new'].title,'New café')
        self.assertEqual(after.milestones['new'].description,'Preserve 雪.')
        self.assertFalse(after.milestone_status('new')['acceptance']['accepted'])
        check_project(after,generated=True,strict_evidence=True)

    def test_retained_declaration_and_child_tampering_is_rejected(self):
        self.world(complete=True);self.apply(self.transfer(request_id='retained:1'))
        path=self.root/'task-state.json';original=decode_state(path.read_bytes(),str(path))
        for kind in ('prerequisite','owner','child'):
            changed=deepcopy(original);event=changed['sequence_transfers'][0]
            if kind=='prerequisite': event['composition']['delivery']['gate_prerequisites']['G44.1']['after']['requires']=[]
            elif kind=='owner': event['composition']['delivery']['ownership']['01.02']['after']=[]
            else: changed['lifecycle'][-1]['reason']='Unrelated authorization'
            atomic_write(path,dumps_state(changed))
            with self.assertRaises(TaskError): Tracker(self.root)
        atomic_write(path,dumps_state(original));check_project(Tracker(self.root),generated=True,strict_evidence=True)
