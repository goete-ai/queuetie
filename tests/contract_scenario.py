"""Shared real-process checks of JSON streams, exit codes and canonical operations."""
import json
import os
from pathlib import Path
import subprocess


def run_scenario(command, root, *, env=None):
    root = Path(root); root.mkdir(parents=True)
    records=[]; seen=set()
    def run(*args, expected=0):
        argv=[*map(str,command),'--root',str(root),*map(str,args),'--json']
        p=subprocess.run(argv,env=env,cwd=root,text=True,encoding='utf-8',capture_output=True,timeout=60)
        records.append(dict(argv=argv,exit=p.returncode,stdout=p.stdout,stderr=p.stderr))
        assert p.returncode==expected, (argv,p.stdout,p.stderr)
        assert not (p.stderr if expected in (0,1,3) else p.stdout)
        value=json.loads(p.stdout if expected in (0,1,3) else p.stderr)
        assert value['schema_version']==1 and value['exit_code']==expected
        assert value['ok']==(expected in (0,1,3))
        if value['ok']:seen.add(args[0])
        return value['data'] if value['ok'] else value['error']
    run('init')
    assert run('providers','list','--no-user-config','--no-user-directory','--no-entry-points',
               '--trust-store',root.parent/(root.name+'-provider-trust'))['metadata_only']
    before_model={str(p.relative_to(root)): (p.read_bytes(), p.stat().st_mtime_ns)
                  for p in root.rglob('*') if p.is_file()}
    described=run('model','describe','--provider','missing','--spec','opaque',
                  '--no-user-config','--no-user-directory','--no-entry-points',
                  '--trust-store',root.parent/(root.name+'-provider-trust'))
    assert described['model_override']=={'provider':'missing','spec':'opaque'}
    assert described['model_resolution']['status']=='unvalidated'
    assert described['model_resolution']['reason']=='provider_missing'
    assert before_model=={str(p.relative_to(root)): (p.read_bytes(), p.stat().st_mtime_ns)
                          for p in root.rglob('*') if p.is_file()}
    first=run('add','--title','First café'); assert first['task']=='01.01'
    run('edit','01.01','--priority','4')
    assert run('prerequisites','task:01.01:completion')['targets']==['01.01']
    assert run('disposition','01.01','--to','unplanned','--reason','Review','--dry-run')['can_apply']
    assert not run('move','01.01','--source','01.01=none','--detach')['changed']
    observed=run('note','01.01','-m','Observed, not completed','--request-id','contract-note')
    assert not observed['note']['completion_evidence']
    run('status','01.01'); run('next','--id'); run('plan'); run('select','01.01');run('select','--clear')
    run('defer','01.01','--reason','Waiting');run('undefer','01.01')
    run('done','01.01','-m','Verified');run('reopen','01.01','--reason','Review')
    run('remove','01.01');run('restore','01.01');run('sync');run('check','--generated')
    run('compare',root/'TASKS.md')
    run('add','--title','Second','--requires','01.01')
    assert run('status','99.99',expected=2)['code']=='unknown_identity'
    assert run('done','01.02','--no-message',expected=2)['code']=='unmet_prerequisites'
    assert run('add','01.01','--title','Duplicate',expected=2)['code']=='conflict'
    assert run('status','--unknown-flag',expected=2)['code']=='invalid_arguments'
    message=root/'invalid.txt';message.write_bytes(b'\xff')
    assert run('done','01.01','--message-file',message,expected=2)['code']=='invalid_data'
    incoming=root/'incoming.md';incoming.write_bytes((root/'TASKS.md').read_bytes().replace(b'"priority": 4',b'"priority": 7'))
    assert run('compare',incoming,expected=1)['metadata_changes']
    assert seen=={'init','add','remove','edit','done','reopen','restore','status','plan','select','defer','undefer','sync','check','compare','note','next','providers','model','move','prerequisites','disposition'}
    return dict(passed=True,records=records)
