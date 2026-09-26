"""16.04 public model-check workflow shared by source, wrapper and sdist wheel."""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess

PLUGIN = '''from queuetie.provider_api import ModelSpecResult, Diagnostic, InvalidModelSpecError
print("IMPORT NOISE")
class Plugin:
 api_version=1
 provider_id="example"
 plugin_version="1.0"
 description_schema="example.checks.v1"
 def parse_model_spec(self, raw_spec, *, config):
  print("PARSER NOISE")
  if raw_spec == "invalid": raise InvalidModelSpecError("bad \\x1b[31m\\u202e model")
  if raw_spec == "crash": raise RuntimeError("PRIVATE CRASH TEXT")
  return ModelSpecResult({"raw":raw_spec},diagnostics=(Diagnostic("notice","local \\x1b[31m\\u202e warning","warning"),))
plugin=Plugin()
'''


def snapshot(root):
    # Names, directory metadata, regular bytes/modes/mtimes; a check may only open
    # the existing advisory lock, not create tracker/provider/cache outputs.
    return {str(p.relative_to(root)): (p.stat().st_mode,p.stat().st_mtime_ns,
            p.read_bytes() if p.is_file() else None) for p in [root,*root.rglob('*')]}


def run_scenario(command, root, *, env=None):
    root=Path(root);root.mkdir(parents=True,exist_ok=False)
    project=root/'project';project.mkdir(mode=0o700)
    home=root/'home';home.mkdir(mode=0o700)
    outside=root/'outside';outside.mkdir(mode=0o700)
    environment=dict(os.environ if env is None else env,HOME=str(home),
        XDG_CONFIG_HOME=str(home/'config'),XDG_STATE_HOME=str(home/'state'),PYTHONDONTWRITEBYTECODE='1')
    records=[]

    def run(*args,expected=0,readonly=True,human=False):
        before=snapshot(root) if readonly else None
        argv=[*map(str,command),'--root',str(project),*map(str,args),*([] if human else ['--json'])]
        proc=subprocess.run(argv,cwd=outside,env=environment,capture_output=True,text=True,timeout=90)
        row=dict(argv=argv,cwd=str(outside),exit_code=proc.returncode,expected=expected,
                 stdout=proc.stdout,stderr=proc.stderr,readonly=readonly)
        records.append(row)
        assert proc.returncode==expected,row
        assert not (proc.stderr if expected==0 else proc.stdout),row
        if readonly:assert snapshot(root)==before,('read-only check wrote files',row)
        text=proc.stdout if expected==0 else proc.stderr
        assert 'IMPORT NOISE' not in text and 'PARSER NOISE' not in text and 'PRIVATE CRASH TEXT' not in text,row
        if human:
            assert '\x1b' not in text and '\u202e' not in text,row
            return text
        payload=json.loads(text)
        assert payload['command']==args[0] and payload['ok']==(expected==0),row
        assert payload['exit_code']==expected,row
        return payload['data'] if expected==0 else payload['error']

    def check(*args,expected=0,human=False):
        value=run('check',*args,expected=expected,human=human)
        if human:return value
        if expected:
            assert value['code']=='model_validation_failed',value
            value=value['details']['check']
            assert value['result']=='failed' and 'journal' in value,value
        return value['model_check']

    run('init',readonly=False)
    config=project/'queuetie.toml'
    config.write_text(config.read_text()+'\n[providers.discovery]\ninclude_user=false\n'
        'include_entry_points=false\ndirectories=["plugins"]\n')
    plugins=project/'plugins';plugins.mkdir(mode=0o700)
    (plugins/'example.py').write_text(PLUGIN)
    empty=check('--strict-models','--single-model-units')
    assert empty['counts']['tasks']==0 and not empty['issues'],empty
    raw='\ufeff café\r\n  ${HOME} \\u1234 \x1b[31m\u202e  '
    for ident,spec,provider,unit in [('01.01',raw,'example','joint'),('01.02',None,None,'joint'),
        ('01.03','invalid','example','conflict'),('01.04','crash','example','conflict'),
        ('01.05','opaque','absent',None),('01.06',raw,'example',None),('01.07','invalid','example',None)]:
        options=[] if unit is None else ['--unit',unit]
        if spec is not None:options+=['--model-provider',provider,'--model-spec',spec,'--model-validation','skip']
        run('add',ident,'--title','Task '+ident,*options,readonly=False)
    run('done','01.03','-m','Completed before current interpretation.',readonly=False)
    run('done','01.07','-m','Historical completion retained.',readonly=False)
    run('remove','01.07','--allow-done',readonly=False)
    ordinary=run('check','--generated','--strict-evidence')
    assert 'model_check' not in ordinary,ordinary
    untrusted=check('--models')
    assert untrusted['counts']['warnings']==5 and untrusted['counts']['errors']==0,untrusted
    assert not (home/'state').exists(),'check created trust records'
    assert check('--strict-models',expected=2)['counts']['errors']==5
    review=run('providers','show','example','--review')
    run('providers','approve','example','--candidate',review['artifact']['identity']['candidate_id'],
        '--fingerprint',review['artifact']['fingerprint'],readonly=False)
    plan=run('plan')
    live=check('--models',expected=2)
    assert live['counts']['tasks']==6 and live['counts']['live_completed']==1,live
    assert live['counts']['errors']==2 and live['counts']['warnings']==1,live
    assert live['tasks'][0]['model_override']['spec']==raw,live
    assert live['tasks'][0]['model_resolution']['description']['raw']==raw,live
    assert [i['task'] for i in live['issues']]==['01.03','01.04','01.05'],live
    assert check('--strict-models',expected=2)['counts']['errors']==3
    archived=check('--models','--model-scope','archived',expected=2)
    assert archived['counts']['tasks']==1 and archived['counts']['archived_completed']==1,archived
    assert archived['tasks'][0]['task']=='01.07' and archived['tasks'][0]['archive']['complete'],archived
    combined=check('--models','--model-scope','all','--single-model-units',expected=2)
    assert combined['counts']['tasks']==7 and combined['counts']['errors']==5,combined
    assert [i.get('task',i.get('unit')) for i in combined['issues']]==[
        '01.03','01.04','01.05','01.07','unit:joint','unit:conflict'],combined
    assert combined['scope']['units']=='live',combined
    archived_units=check('--models','--model-scope','archived','--single-model-units',expected=2)
    assert archived_units['counts']['tasks']==1 and archived_units['counts']['errors']==3,archived_units
    assert archived_units['scope']['units']=='live',archived_units
    unit_only=check('--single-model-units',expected=2)
    assert unit_only['tasks']==[] and not unit_only['policies']['models'],unit_only
    assert unit_only['counts']['errors']==2,unit_only
    human=check('--models','--model-scope','all','--single-model-units',expected=2,human=True)
    assert '\\u001b' in human and '\\u202e' in human and '01.07' in human and 'Counts:' in human,human
    assert run('plan')==plan,'inspection changed scheduling'
    for ident in ('01.03','01.04','01.05'):
        run('edit',ident,'--clear-model',readonly=False)
    run('edit','01.02','--model-provider','example','--model-spec',raw,'--model-validation','skip',readonly=False)
    repaired=check('--strict-models','--single-model-units','--generated','--strict-evidence')
    assert repaired['counts']['resolutions']['valid']==3 and repaired['counts']['resolutions']['not_applicable']==3,repaired
    assert repaired['counts']['unit_states']==dict(delegate=2,uniform=2,mixed=0,conflict=0),repaired
    assert check('--strict-models','--model-scope','archived',expected=2)['counts']['errors']==1
    assert check('--models','--model-scope','all',expected=2)['counts']['errors']==1
    assert run('check','--model-scope','all',expected=2)['code']=='invalid_arguments'
    assert '--single-model-units' in run('check','--help',human=True)
    assert check('--single-model-units')['counts']['errors']==0
    return dict(passed=True,commands=len(records),records=records,complete_scope_reports=True,
        exact_requests=True,completed_and_archived=True,single_model_policy=True,
        scheduling_unchanged=True,all_checks_readonly=True,no_persisted_resolution=True)
