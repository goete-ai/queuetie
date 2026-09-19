"""Public-command acceptance of JSON, defaults, previews and packaged Bash completion."""
import json
import os
from pathlib import Path
import subprocess
import sys


def run_scenario(command, root, *, env=None, completion_asset, python=sys.executable):
    root=Path(root);root.mkdir(parents=True)
    environment=dict(os.environ if env is None else env)
    records=[]
    raw_config=('# Preserve these deliberate user settings and spacing.\nschema=1\n'
                '[files]\ntasks="planning/WORK.md"\ntodo="queue/NEXT.md"\ndone="history/FINISHED.md"\n'
                '[defaults]\nforecast_length=2\npriority=17\ngroup="04"\n')
    (root/'queuetie.toml').write_text(raw_config)
    def run(*args,expected=0):
        argv=[*map(str,command),'--root',str(root),*map(str,args),'--json']
        p=subprocess.run(argv,cwd=root,env=environment,text=True,encoding='utf-8',capture_output=True,timeout=90)
        records.append(dict(argv=argv,exit=p.returncode,expected=expected,stdout=p.stdout,stderr=p.stderr))
        assert p.returncode==expected,(argv,p.stdout,p.stderr)
        assert not (p.stderr if expected in (0,1,3) else p.stdout), (argv,p.stdout,p.stderr)
        value=json.loads(p.stdout if expected in (0,1,3) else p.stderr)
        assert value['schema_version']==1 and value['ok']==(expected in (0,1,3)) and value['exit_code']==expected
        return value['data'] if value['ok'] else value['error']
    def snapshot():
        return {str(p.relative_to(root)):(p.read_bytes() if p.is_file() else None,p.stat().st_mtime_ns)
                for p in [root,*root.rglob('*')]}
    def preview(*args,expected=0):
        before=snapshot();value=run(*args,'--dry-run',expected=expected)
        assert before==snapshot(),('preview changed project',args)
        return value
    run('init');assert (root/'queuetie.toml').read_text()==raw_config
    journal=root/'history/FINISHED.md';handwritten=journal.read_bytes()+b'\nHandwritten history retained.\n';journal.write_bytes(handwritten)
    run('add','--sequence','delivery','--title','Delivery')
    for title in ('First','Second'):
        run('add','--title',title,'--in-sequence','delivery')
    run('add','--title','Independent')
    assert preview('add','--title','Unreserved')['candidate_id']=='04.04'
    assert len(run('plan')['forecast'])==2
    assert run('status')['defaults']==dict(forecast_length=2,priority=17,group='04')
    result=preview('edit','04.01','--priority','3','--description','Acceptance café.')
    assert result['fields']['04.01']['priority']==dict(before=17,after=3)
    run('edit','04.01','--priority','3','--description','Acceptance café.')
    assert run('status','04.01')['priority']==3
    assert preview('done','04.02','--no-message',expected=2)['code']=='unmet_prerequisites'
    result=preview('done','04.01','--message','Verified first.')
    assert result['completion']['new_event'] and result['completion']['message']=='Verified first.\n'
    run('done','04.01','--message','Verified first.')
    once=journal.read_bytes();run('done','04.01','--message','Verified first.');assert journal.read_bytes()==once
    run('done','04.02','--no-message')
    run('check','--generated','--strict-evidence')
    result=preview('reopen','04.01','--reason','Review')
    assert not result['can_apply'] and result['required_also']==['04.02']
    preview('reopen','04.01','--reason','Review','--also','04.02')
    before=journal.read_bytes();run('reopen','04.01','--reason','Review','--also','04.02');assert journal.read_bytes()==before
    preview('edit','--sequence','delivery','--items','04.01','04.02')
    run('done','04.01','--message','Verified first.');run('done','04.02','--no-message')
    preview('remove','04.03');run('remove','04.03');preview('restore','04.03');run('restore','04.03')
    assert run('status','99.99',expected=2)['code']=='unknown_identity'
    assert run('add','04.01','--title','Duplicate',expected=2)['code']=='conflict'
    assert run('status','--not-a-flag',expected=2)['code']=='invalid_arguments'
    assert run('done','04.03','--editor','--dry-run',expected=2)['code']=='invalid_arguments'
    assert run('status','04.03')['priority']==17
    (root/'queuetie.toml').write_text(raw_config.replace('priority=17','priority=5').replace('group="04"','group="07"'))
    added=run('add','--title','New settings');assert added['task']=='07.01' and added['priority']==5
    assert run('status','04.03')['priority']==17
    run('sync');run('check','--generated','--strict-evidence')
    history=run('status','04.01','--history');assert [e['operation'] for e in history['history']]==['done','reopen','done']
    assert journal.read_bytes().startswith(handwritten)
    (root/'.task-state.lock').unlink()
    before=snapshot()
    shell='source "$1"; shift; COMP_WORDS=(queuetie "$@"); COMP_CWORD=$((${#COMP_WORDS[@]}-1)); _queuetie_complete; printf "%s\\n" "${COMPREPLY[@]}"'
    bash_env=dict(environment,QUEUETIE_COMPLETION_PYTHON=str(python));bash_env.pop('BASH_ENV',None);bash_env.pop('ENV',None)
    argv=['bash','--noprofile','--norc','-c',shell,'polish-completion',str(completion_asset),'--root',str(root),'status','04.']
    p=subprocess.run(argv,cwd=root,env=bash_env,text=True,capture_output=True,timeout=30)
    records.append(dict(argv=argv,exit=p.returncode,expected=0,stdout=p.stdout,stderr=p.stderr))
    assert p.returncode==0 and not p.stderr,(p.stdout,p.stderr)
    assert p.stdout.splitlines()==['04.01','04.02','04.03']
    assert before==snapshot() and not (root/'.task-state.lock').exists()
    run('check','--generated','--strict-evidence')
    state=json.loads((root/'task-state.json').read_text())
    assert not any(v for k,v in state.items() if k.startswith('pending_'))
    return dict(passed=True,records=records,previews_preserved_bytes_and_mtimes=True,
                completion_preserved_bytes_and_mtimes=True,handwritten_history_preserved=True,
                no_unresolved_receipts=True)
