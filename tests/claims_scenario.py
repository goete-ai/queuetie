"""Connected cooperative workflow executed identically from source/launcher/wheel."""
from __future__ import annotations
from contextlib import contextmanager
from datetime import datetime,timezone
import json
import multiprocessing
import os
from pathlib import Path
import subprocess
import sys
import time
from unittest import mock

from queuetie.api import Project
from queuetie.claim_operations import claim_task
from queuetie.errors import TaskError
from queuetie.storage import atomic_write


def _compete(root,name,connection):
    from queuetie.claim_operations import state_lock
    writes=[]
    @contextmanager
    def barrier(directory):
        connection.send('captured');connection.recv()
        with state_lock(directory):yield
    def write(path,content):
        writes.append(str(path));atomic_write(path,content)
    try:
        with mock.patch('queuetie.claim_operations.state_lock',barrier),mock.patch('queuetie.operations.atomic_write',side_effect=write):
            try:
                _,result=claim_task(root,'first',claimant=name,request_id='race.'+name)
                reply=dict(winner=True,claimant=name,operation_id=result['event']['operation_id'])
            except TaskError as error:
                reply=dict(winner=False,code=error.code,reason=error.details.get('reason'))
        connection.send(dict(reply,writes=len(writes)))
    finally:connection.close()


def _crash(root,connection):
    try:
        _,result=claim_task(root,'first',claimant='crashed',lease='1s',request_id='crash')
        connection.send(result['claim']);connection.recv()
    finally:connection.close()


def _cleanup(processes):
    for process in processes:
        if process.pid is not None:
            process.join(5)
            if process.is_alive():process.kill();process.join(5)


def scenario(root,cli):
    root=Path(root).resolve();root.mkdir(parents=True)
    receipts=[]
    def call(*words,expect=0):
        args=[*cli,'--root',str(root),*words,'--json']
        result=subprocess.run(args,text=True,capture_output=True,timeout=60)
        receipts.append(dict(argv=args,exit_code=result.returncode,stdout=result.stdout,stderr=result.stderr))
        assert result.returncode==expect,(args,result.stdout,result.stderr)
        value=json.loads(result.stderr if expect==2 else result.stdout)
        assert value['exit_code']==expect
        return value['error'] if expect==2 else value['data']
    call('init')
    for ident,title,extra in (('01.01','First',['--aliases','first']),('02.01','Joint A',['--unit','pair']),
                              ('02.02','Joint B',['--unit','pair']),('03.01','Independent',[])):
        call('add',ident,'--title',title,*extra)
    # No claims: compare the same supported reads through the actual CLI/API.
    project=Project(root);original=project.capture()
    assert call('next')==original.next_task().data
    assert call('plan')==original.plan().data
    before_done=(root/'DONE.md').read_bytes()
    context=multiprocessing.get_context('spawn');pairs=[context.Pipe(),context.Pipe()]
    processes=[context.Process(target=_compete,args=(root,name,pair[1])) for name,pair in zip(('alpha','beta'),pairs)]
    results=[]
    try:
        for process,pair in zip(processes,pairs):process.start();pair[1].close()
        for pair in pairs:assert pair[0].poll(30);assert pair[0].recv()=='captured'
        for pair in pairs:pair[0].send('release')
        for pair in pairs:assert pair[0].poll(30);results.append(pair[0].recv())
    finally:
        _cleanup(processes)
        for pair in pairs:pair[0].close();pair[1].close()
    assert all(p.exitcode==0 for p in processes),results
    winners=[r for r in results if r['winner']];losers=[r for r in results if not r['winner']]
    assert len(winners)==len(losers)==1 and losers[0]['writes']==0 and losers[0]['reason']=='claim_conflict',results
    assert (root/'DONE.md').read_bytes()==before_done
    call('release','first','--claimant',winners[0]['claimant'],'--request-id','race.release')
    call('select','first')
    preview=call('claim','first','--claimant','alpha','--lease','5m','--request-id','first.claim','--dry-run')
    claimed=call('claim','first','--claimant','alpha','--lease','5m','--request-id','first.claim','--expected-revision',preview['revision'])
    repeated=call('claim','first','--claimant','alpha','--lease','5m','--request-id','first.claim')
    assert repeated['already_applied'] and repeated['event']==claimed['event']
    assert call('next')['task']=='01.01'
    next_beta=call('next','--claimant','beta');assert next_beta['task']=='02.01' and next_beta['claim_skips'][0]['claim']['claimant']=='alpha'
    joint=call('claim','02.02','--claimant','beta','--request-id','joint')
    assert joint['tasks']==['02.01','02.02']
    assert call('claim','02.01','--claimant','gamma',expect=2)['details']['reason']=='claim_conflict'
    call('renew','02.01','--claimant','beta','--lease','5m','--request-id','joint.renew')
    call('takeover','first','--claimant','gamma','--force','--reason','Explicit handoff','--request-id','handoff')
    call('release','first','--claimant','gamma','--request-id','handoff.release')
    call('claim','first','--claimant','alpha','--request-id','first.again')
    call('done','first','--message','Actual connected implementation check passed.')
    assert call('status','first','--history')['claim_history'][-1]['cause']['operation']=='done'
    call('done','02.01','--message','Actual first joint part checked.')
    assert 'claim' not in call('status','02.02')
    call('claim','02.02','--claimant','beta','--request-id','joint.remaining')
    call('release','02.02','--claimant','beta','--request-id','joint.release')
    call('claim','03.01','--claimant','gamma','--request-id','declined')
    call('disposition','03.01','--to','rejected','--reason','Attempt declined','--resolution','failed-attempt','--evidence-message','Measured result failed')
    assert call('status','03.01','--history')['claim_history'][-1]['cause']['operation']=='withdraw'
    call('disposition','03.01','--to','planned','--reason','Fresh review','--group-only')
    assert 'claim' not in call('status','03.01')
    retained=call('status','first','--history')['claim_history']
    call('remove','first','--allow-done');call('restore','01.01')
    assert call('status','first','--history')['claim_history']==retained
    call('reopen','first','--reason','Another attempt')
    parent,child=context.Pipe();process=context.Process(target=_crash,args=(root,child))
    try:
        process.start();child.close();assert parent.poll(30);lease=parent.recv()
        captured=project.capture()
    finally:
        if process.pid is not None:process.kill();process.join(5)
        parent.close();child.close()
    assert process.exitcode<0
    deadline=datetime.fromisoformat(lease['expires_at'])
    time.sleep(max(0,(deadline-datetime.now(timezone.utc)).total_seconds())+0.05)
    assert project.refresh(captured).status('first').data['claim']['reclaimable']
    call('takeover','first','--claimant','beta','--request-id','after.crash')
    assert captured.status('first').data['claim']['claimant']=='crashed'
    events=call('status','first','--history')['claim_history']
    assert [e['operation'] for e in events[-3:]]==['claim','expire','takeover']
    call('release','first','--claimant','beta','--request-id','after.crash.release')
    api=project.command('claim_task',dict(ident='first',claimant='api',request_id='api.claim'))
    assert api.data['claim']['claimant']=='api'
    project.command('renew_claim',dict(ident='first',claimant='api',lease='1m',request_id='api.renew'))
    project.command('release_claim',dict(ident='first',claimant='api',request_id='api.release'))
    assert call('check','--generated','--strict-evidence')['warnings']==[]
    import queuetie.claim_operations,queuetie.api
    return dict(passed=True,commands=receipts,origins=dict(claims=queuetie.claim_operations.__file__,api=queuetie.api.__file__),
                concurrency=results,killed_claimant=True,expiry_reclaimed=True,joint_unit=True,history_preserved=True,
                unchanged_default=True,original_snapshot=True,completion_evidence_count=sum(
                    event['operation']=='done' for event in project.capture().status('first',history=True).data['history']))


def run_scenario(python,root,*,cli,env,scenario_path=None):
    path=scenario_path or Path(__file__)
    result=subprocess.run([str(python),'-B',str(path),'--run',str(root),json.dumps(list(map(str,cli)))],
        env=env,text=True,capture_output=True,timeout=180)
    if result.returncode:raise AssertionError(result.stdout+result.stderr)
    return json.loads(result.stdout)


if __name__=='__main__':
    if sys.argv[1:2]==['--run']:
        print(json.dumps(scenario(Path(sys.argv[2]),json.loads(sys.argv[3])),ensure_ascii=True))
