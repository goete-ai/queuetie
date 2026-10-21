"""36.02: real lock races, killed claimants and every claim publication boundary."""
from contextlib import contextmanager
from copy import deepcopy
from datetime import timedelta
import json
import multiprocessing
from pathlib import Path
import tempfile
from unittest import mock

from queuetie.claim_operations import claim_task, takeover_claim
from queuetie.claim_state import hash_data
from queuetie.errors import TaskError
from queuetie.operations import initialize,add_task,change_state,done_task
from queuetie.commitments import disposition_tasks
from queuetie.state_storage import decode_state
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker
from disposition_storage_support import managed
from test_product import ProductCase
from test_claims import NOW, at


def competing_claim(root, claimant, connection):
    from queuetie.claim_operations import state_lock
    writes=[]
    @contextmanager
    def barrier(directory):
        connection.send(('captured',claimant));connection.recv()
        with state_lock(directory):yield
    def write(path,content):
        writes.append(str(path));atomic_write(path,content)
    try:
        with at(NOW),mock.patch('queuetie.claim_operations.state_lock',barrier),mock.patch('queuetie.operations.atomic_write',side_effect=write):
            try:
                _,result=claim_task(root,'01.01',claimant=claimant,request_id=claimant)
                response=dict(winner=True,event=result['event']['operation_id'])
            except TaskError as error:
                response=dict(winner=False,code=error.code,reason=error.details.get('reason'))
        connection.send(dict(response,writes=writes))
    finally:connection.close()


def killed_claimant(root, connection):
    try:
        with at(NOW):
            _,report=claim_task(root,'01.01',claimant='crashing',lease='10s',request_id='crash')
        connection.send(report['event']['operation_id'])
        connection.recv()
    finally:connection.close()


class ClaimRecoveryTests(ProductCase):
    def setup_project(self,root):
        initialize(root);config=root/'queuetie.toml'
        config.write_bytes(config.read_bytes()+b'\n[views]\npending = "Roadmap.md"\n')
        add_task(root,'01.01',title='Candidate',aliases=['idea'])
        return Tracker(root)

    def test_two_real_competing_processes_have_one_winner_and_a_typed_read_only_loser(self):
        self.setup_project(self.root);context=multiprocessing.get_context('spawn')
        pairs=[context.Pipe(),context.Pipe()]
        processes=[context.Process(target=competing_claim,args=(self.root,name,pair[1])) for name,pair in zip(('alpha','beta'),pairs)]
        results=[]
        try:
            for process,pair in zip(processes,pairs):process.start();pair[1].close()
            for pair in pairs:self.assertTrue(pair[0].poll(30));self.assertEqual(pair[0].recv()[0],'captured')
            for pair in pairs:pair[0].send('release')
            for pair in pairs:self.assertTrue(pair[0].poll(30));results.append(pair[0].recv())
        finally:
            for process in processes:
                if process.pid is not None:
                    process.join(10)
                    if process.is_alive():process.kill();process.join(10)
            for pair in pairs:pair[0].close();pair[1].close()
        self.assertTrue(all(p.exitcode==0 for p in processes),results)
        winners=[r for r in results if r['winner']];losers=[r for r in results if not r['winner']]
        self.assertEqual((len(winners),len(losers)),(1,1),results)
        self.assertEqual((losers[0]['code'],losers[0]['reason'],losers[0]['writes']),('conflict','claim_conflict',[]))
        tracker=Tracker(self.root);self.assertEqual(len(tracker.state['claim_events']),1)
        self.assertEqual(next(iter(tracker.state['claims'].values()))['operation_id'],winners[0]['event'])

    def test_sigkilled_claimant_retains_history_then_expires_and_is_reclaimed_at_the_deadline(self):
        self.setup_project(self.root);context=multiprocessing.get_context('spawn');parent,child=context.Pipe()
        process=context.Process(target=killed_claimant,args=(self.root,child))
        try:
            process.start();child.close();self.assertTrue(parent.poll(30));event=parent.recv()
        finally:
            if process.pid is not None:process.kill();process.join(10)
            parent.close();child.close()
        self.assertLess(process.exitcode,0);before=managed(self.root)
        with at(NOW+timedelta(seconds=9)):
            self.assertFalse(Tracker(self.root).status('idea')['claim']['reclaimable'])
            with self.assertRaises(TaskError):takeover_claim(self.root,'idea',claimant='replacement')
        self.assertEqual(managed(self.root),before)
        with at(NOW+timedelta(seconds=10)):
            self.assertTrue(Tracker(self.root).status('idea')['claim']['reclaimable'])
            _,taken=takeover_claim(self.root,'idea',claimant='replacement',request_id='after-crash')
            self.assertEqual(taken['event']['before']['claim_id'],event)
            self.assertEqual([e['operation'] for e in Tracker(self.root).status('idea',history=True)['claim_history']],['claim','expire','takeover'])

    def test_before_and_after_each_command_publication_boundary_recovers_original_identity_once(self):
        for operation in ('claim','renew','release','takeover'):
            for step in range(1,4):
                for after in (False,True):
                    with self.subTest(operation=operation,step=step,after=after),tempfile.TemporaryDirectory() as d:
                        root=Path(d);self.setup_project(root)
                        with at(NOW):
                            if operation!='claim':claim_task(root,'idea',claimant='alpha',lease='10s')
                        now=NOW+timedelta(seconds=10) if operation=='takeover' else NOW
                        options=dict(operation=operation,claimant='beta' if operation=='takeover' else 'alpha',request_id='request')
                        paths=[]
                        def write(path,text):
                            paths.append(path)
                            if len(paths)==step and not after:raise OSError('claim boundary')
                            atomic_write(path,text)
                            if len(paths)==step and after:raise OSError('claim boundary')
                        before=Tracker(root).file_bytes('done')
                        with at(now),mock.patch('queuetie.operations.atomic_write',side_effect=write):
                            with self.assertRaisesRegex(OSError,'claim boundary'):claim_task(root,'idea',**options)
                        raw=decode_state((root/'task-state.json').read_bytes(),'state')
                        pending=raw.get('pending_claim');event=pending['event'] if pending else next((e for e in raw.get('claim_events',[]) if e['request_id']=='request'),None)
                        with at(now):
                            if after:change_state(root,'sync')
                            _,report=claim_task(root,'idea',**options);change_state(root,'sync')
                            final=Tracker(root)
                            actual=next(e for e in final.state['claim_events'] if e['request_id']=='request')
                            if event:self.assertEqual(actual,event)
                            self.assertEqual(final.file_bytes('done'),before)
                            saved=managed(root);_,repeated=claim_task(root,'01.01',**options)
                            self.assertTrue(repeated['already_applied']);self.assertEqual(managed(root),saved)
                            self.assertIsNone(final.state['pending_claim'])
                            self.assertNotIn(final.config.tasks,paths);self.assertNotIn(final.config.done,paths)

    def test_changed_or_semantically_tampered_claim_receipt_is_refused_without_overwriting_inputs(self):
        for mutation in ('catalogue','config','state','event'):
            with self.subTest(mutation=mutation),tempfile.TemporaryDirectory() as d:
                root=Path(d);self.setup_project(root);calls=[]
                def write(path,text):
                    calls.append(path)
                    if len(calls)==2:raise OSError('stop')
                    atomic_write(path,text)
                with at(NOW),mock.patch('queuetie.operations.atomic_write',side_effect=write):
                    with self.assertRaises(OSError):claim_task(root,'idea',claimant='alpha',request_id='key')
                state_path=root/'task-state.json';state=decode_state(state_path.read_bytes(),'state')
                if mutation in ('catalogue','config'):
                    path=root/('TASKS.md' if mutation=='catalogue' else 'queuetie.toml');path.write_bytes(path.read_bytes()+b'\n# Concurrent edit\n')
                elif mutation=='state':
                    state['selections'].append(dict(task='01.01',reason='Concurrent choice',at_commit=None));atomic_write(state_path,json.dumps(state)+'\n')
                else:
                    receipt=state['pending_claim'];receipt['event']['after']['claimant']='forged'
                    receipt['intent_sha256']=hash_data({k:v for k,v in receipt.items() if k!='intent_sha256'})
                    atomic_write(state_path,json.dumps(state)+'\n')
                saved=managed(root)
                with at(NOW),self.assertRaises(TaskError):change_state(root,'sync')
                self.assertEqual(managed(root),saved)

    def test_completion_and_rejection_recovery_end_claims_once_without_losing_history(self):
        for operation,steps in (('done',5),('reject',4)):
            for step in range(1,steps+1):
                with self.subTest(operation=operation,step=step),tempfile.TemporaryDirectory() as d:
                    root=Path(d);self.setup_project(root)
                    with at(NOW):claim_task(root,'idea',claimant='alpha')
                    calls=[]
                    def write(path,text):
                        calls.append(path);atomic_write(path,text)
                        if len(calls)==step:raise OSError('native boundary')
                    with at(NOW),mock.patch('queuetie.operations.atomic_write',side_effect=write):
                        with self.assertRaises(OSError):
                            if operation=='done':done_task(root,'idea',message='Actual implementation passed')
                            else:disposition_tasks(root,['idea'],'rejected',reason='Declined',request_id='reject')
                    with at(NOW):change_state(root,'sync');change_state(root,'sync')
                    tracker=Tracker(root);self.assertFalse(tracker.state['claims'])
                    endings=[e for e in tracker.state['claim_events'] if e['operation']=='end'];self.assertEqual(len(endings),1)
                    self.assertEqual(endings[0]['reason'],'done' if operation=='done' else 'withdraw')


class UnclaimedDifferentialTests(ProductCase):
    def test_complete_next_and_plan_match_the_frozen_pre_claims_baseline(self):
        from claims_unclaimed_fixture import capture
        expected=json.loads((Path(__file__).parent/'fixtures/claims/unclaimed.json').read_text())
        self.assertEqual(expected['baseline_commit'],'8704ef16dcef2a1d95e0aca46d4a1f4d6a9c052d')
        self.assertEqual(capture(self.root),expected['rows'])
        state=Tracker(self.root).state  # schema 11 (38.02) carries empty claim keys
        self.assertFalse(state.get('claims') or state.get('claim_events') or state.get('pending_claim'))
