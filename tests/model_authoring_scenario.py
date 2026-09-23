"""Provider-free 13.03 acceptance shared by source, fresh wrapper and installed wheel."""
from __future__ import annotations
import json
import os
from pathlib import Path
import subprocess


def run_scenario(command, root, *, env=None):
    root=Path(root)
    root.mkdir(parents=True,exist_ok=False)
    environment=dict(os.environ if env is None else env)
    records=[]

    def run(*args, raw=None, expected=0):
        argv=[*map(str,command),'--root',str(root),*args,'--json']
        result=subprocess.run(argv,cwd=root,env=environment,input=raw,capture_output=True,timeout=90)
        row={'argv':argv,'exit_code':result.returncode,'expected':expected,
             'stdout':result.stdout.decode('utf-8'),'stderr':result.stderr.decode('utf-8')}
        records.append(row)
        assert result.returncode==expected,row
        envelope=json.loads(row['stdout'] if expected==0 else row['stderr'])
        assert envelope['schema_version']==1 and envelope['command']==args[0],row
        if expected:
            assert not result.stdout and not envelope['ok'],row
            return envelope['error']
        assert envelope['ok'],row
        return envelope['data']

    def snapshot():
        return {str(p.relative_to(root)):(p.read_bytes(),p.stat().st_mtime_ns,p.stat().st_mode)
                for p in root.rglob('*') if p.is_file() and p.name!='.task-state.lock'}

    def request(ident):
        return run('status',ident)['metadata'].get('model_override')

    run('init')
    spec='\ufeff  café\r\n<!-- task: {} -->\r\n${HOME}\t \n'
    wanted={'provider':'example','spec':spec}
    path=root/'model specification.txt';path.write_bytes(spec.encode('utf-8'))
    before=snapshot()
    preview=run('add','--title','Model request','--model-provider','example','--model-spec-file',str(path),'--dry-run')
    assert preview['candidate_id']=='01.01' and not preview['event_identity_reserved']
    assert preview['fields']['01.01']['model_override']=={'before':None,'after':wanted}
    assert before==snapshot()
    row=run('add','--title','Model request','--aliases','first','--model-provider','example','--model-spec-file',str(path))
    assert row['task']=='01.01' and request('first')==wanted
    row=run('add','--title','Second','--model-provider','example','--model-spec-file','-',raw=spec.encode('utf-8'))
    assert row['task']=='01.02' and request('01.02')==wanted
    run('add','--title','Untouched')
    unchanged=run('status','01.03')
    journal=(root/'DONE.md').read_bytes();state=(root/'task-state.json').read_bytes()
    before=snapshot()
    run('edit','first','--model-provider','example','--model-spec',spec)
    assert before==snapshot(), 'identical override rewrote files'
    preview=run('edit','first','--also','01.02','--model-provider','another','--model-spec','new','--dry-run')
    assert set(preview['fields'])=={'01.01','01.02'} and before==snapshot()
    for ident in ('01.01','01.02'):
        assert preview['fields'][ident]['model_override']=={'before':wanted,'after':{'provider':'another','spec':'new'}}
    run('edit','first','--also','01.02','--model-provider','another','--model-spec','new')
    for ident in ('01.01','01.02'):
        assert request(ident)=={'provider':'another','spec':'new'}
    assert run('status','01.03')==unchanged
    assert (root/'DONE.md').read_bytes()==journal and (root/'task-state.json').read_bytes()==state
    before=snapshot()
    for extra in (['--also','99.99'],['--also','01.01'],['--also','01.02','--requires','01.01']):
        run('edit','first',*extra,'--model-provider','example','--model-spec','must not publish',expected=2)
        assert before==snapshot()
    for flags in (['--model-provider','example'],['--model-spec','x'],
                  ['--model-provider','example','--model-spec-file','-','--description-file','-'],
                  ['--model-provider','example','--model-spec','x','--clear-model']):
        assert run('edit','first',*flags,expected=2)['code']=='invalid_arguments'
        assert before==snapshot()
    for raw in (b'\xff',b'\x00',b' \n',b'x'*16385):
        run('add','--title','Not allocated','--model-provider','example','--model-spec-file','-',raw=raw,expected=2)
        assert before==snapshot()
    row=run('add','--title','Following valid task')
    assert row['task']=='01.04'
    run('edit','first','--description','Edited prose')
    assert request('first')=={'provider':'another','spec':'new'}
    run('edit','first','--also','01.02','--clear-model')
    assert request('first') is None and request('01.02') is None
    before=snapshot()
    run('edit','first','--also','01.02','--clear-model')
    assert before==snapshot()
    run('check','--generated','--strict-evidence')
    return {'passed':True,'whole_pair_authoring':True,'exact_utf8_capture':True,
            'batch_invalid_target_no_partial_publication':True,'provider_execution_required':False,
            'commands':records}
