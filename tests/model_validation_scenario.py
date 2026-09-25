"""16.01 public authoring policies, shared by source, wrapper and installed wheel."""
from __future__ import annotations
import json
import os
from pathlib import Path
import subprocess

PLUGIN = '''from queuetie.provider_api import ModelSpecResult, InvalidModelSpecError
print("IMPORT NOISE")
class Plugin:
 api_version=1
 provider_id="example"
 plugin_version="1.0"
 description_schema="example.policy.v1"
 def parse_model_spec(self, raw_spec, *, config):
  print("PARSE NOISE")
  if raw_spec == "invalid": raise InvalidModelSpecError("rejected")
  return ModelSpecResult({"raw": raw_spec})
plugin=Plugin()
'''


def run_scenario(command, root, *, env=None):
    root = Path(root); root.mkdir(parents=True, exist_ok=False)
    project = root/'project'; project.mkdir(mode=0o700)
    home = root/'home'; home.mkdir(mode=0o700)
    environment = dict(os.environ if env is None else env, HOME=str(home),
                       XDG_CONFIG_HOME=str(home/'config'), XDG_STATE_HOME=str(home/'state'))
    records = []
    def run(*args, expected=0, raw=None):
        argv = [*map(str,command),'--root',str(project),*map(str,args),'--json']
        p = subprocess.run(argv,cwd=root,env=environment,input=raw,capture_output=True,timeout=60)
        row = dict(argv=argv,exit_code=p.returncode,expected=expected,
                   stdout=p.stdout.decode(),stderr=p.stderr.decode())
        records.append(row)
        assert p.returncode == expected,row
        assert not (p.stderr if expected==0 else p.stdout),row
        data = json.loads(p.stdout if expected==0 else p.stderr)
        assert data['schema_version']==1 and data['ok']==(expected==0)
        return data['data'] if expected==0 else data['error']
    def snapshot():
        return {str(p.relative_to(project)):(p.read_bytes(),p.stat().st_mtime_ns)
                for p in project.rglob('*') if p.is_file() and p.name!='.task-state.lock'}
    def outcome(data): return data['model_validation']['results'][0]['model_resolution']
    run('init')
    config=project/'queuetie.toml'
    config.write_text(config.read_text()+'\n[providers.discovery]\ninclude_user=false\ninclude_entry_points=false\ndirectories=["plugins"]\n')
    plugins=project/'plugins';plugins.mkdir(mode=0o700);(plugins/'example.py').write_text(PLUGIN)
    raw='\ufeff  café\r\nline\t${HOME}  '
    a=run('add','01.01','--title','Unvalidated','--model-provider','example','--model-spec-file','-',raw=raw.encode())
    assert outcome(a)['status']=='unvalidated' and outcome(a)['reason']=='provider_untrusted'
    before=snapshot()
    error=run('edit','01.01','--model-provider','example','--model-spec','invalid','--model-validation','required',expected=2)
    assert error['code']=='model_validation_failed' and snapshot()==before
    review=run('providers','show','example','--review')
    run('providers','approve','example','--candidate',review['artifact']['identity']['candidate_id'],
        '--fingerprint',review['artifact']['fingerprint'])
    checked=run('edit','01.01','--model-provider','example','--model-spec',raw,'--model-validation','required')
    assert outcome(checked)['status']=='valid' and outcome(checked)['description']=={'raw':raw}
    assert snapshot()==before,'revalidation rewrote an identical pair'
    run('add','01.02','--title','Second')
    before=snapshot()
    preview=run('edit','01.01','--also','01.02','--model-provider','example','--model-spec','batch','--dry-run')
    assert preview['model_validation']['results'][0]['tasks']==['01.01','01.02'] and snapshot()==before
    error=run('edit','01.01','--also','01.02','--title','Not published','--model-provider','example','--model-spec','invalid',expected=2)
    assert error['details']['model_validation']['results'][0]['model_resolution']['status']=='invalid'
    assert snapshot()==before
    unchecked=run('edit','01.01','--model-provider','example','--model-spec','invalid','--model-validation','skip')
    assert outcome(unchecked)['status']=='unchecked' and outcome(unchecked)['description'] is None
    config.write_text(config.read_text().replace('[providers.discovery]','[providers]\nauthoring_policy="required"\n\n[providers.discovery]'))
    before=snapshot()
    error=run('edit','01.01','--model-provider','missing','--model-spec','raw',expected=2)
    assert error['details']['model_validation']['policy_source']=='project' and snapshot()==before
    raw_view=run('status','01.01');assert 'model_validation' not in raw_view
    assert raw_view['model_override']=={'provider':'example','spec':'invalid'}
    assert 'model_validation' not in run('edit','01.01','--title','Independent edit')
    run('done','01.01','-m','External execution evidence')
    run('reopen','01.01','--reason','More work')
    run('remove','01.01');run('restore','01.01','--reason','Keep request')
    assert run('status','01.01')['model_override']=={'provider':'example','spec':'invalid'}
    run('edit','01.01','--clear-model')
    run('check','--generated','--strict-evidence')
    return dict(passed=True,records=records,commands=len(records),policies=['auto','required','skip'],
                exact_text=True,no_partial_publication=True,no_persisted_validation=True)
