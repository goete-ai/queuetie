"""16.02 public inspection workflow shared by source, wrapper and installed wheel."""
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
 description_schema="example.inspection.v1"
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
    def run(*args, expected=0, plain=False):
        argv = [*map(str, command), '--root', str(project), *map(str,args), *([] if plain else ['--json'])]
        p = subprocess.run(argv, cwd=root, env=environment, capture_output=True, timeout=60)
        row = dict(argv=argv, exit_code=p.returncode, expected=expected,
                   stdout=p.stdout.decode(), stderr=p.stderr.decode())
        records.append(row)
        assert p.returncode == expected, row
        assert not (p.stderr if expected == 0 else p.stdout), row
        assert b'IMPORT NOISE' not in p.stdout and b'PARSE NOISE' not in p.stdout, row
        if plain: return p.stdout.decode()
        data = json.loads(p.stdout if expected == 0 else p.stderr)
        assert data['schema_version'] == 1 and data['ok'] == (expected == 0), row
        return data['data'] if expected == 0 else data['error']
    def snapshot():
        return {str(p.relative_to(project)): (p.read_bytes(), p.stat().st_mtime_ns)
                for p in project.rglob('*') if p.is_file() and p.name != '.task-state.lock'}
    run('init')
    config = project/'queuetie.toml'
    config.write_text(config.read_text()+'\n[providers.discovery]\ninclude_user=false\ninclude_entry_points=false\ndirectories=["plugins"]\n')
    plugins=project/'plugins';plugins.mkdir(mode=0o700);(plugins/'example.py').write_text(PLUGIN)
    raw='\ufeff  caf\u00e9\r\nline\t${HOME}  '
    run('add','01.01','--title','First','--aliases','first','--unit','joint',
        '--model-provider','example','--model-spec',raw,'--model-validation','skip')
    run('add','01.02','--title','Second','--unit','joint',
        '--model-provider','example','--model-spec','invalid','--model-validation','skip')
    run('add','01.03','--title','Later','--model-provider','absent',
        '--model-spec','opaque','--model-validation','skip')
    review=run('providers','show','example','--review')
    run('providers','approve','example','--candidate',review['artifact']['identity']['candidate_id'],
        '--fingerprint',review['artifact']['fingerprint'])
    before=snapshot()
    raw_view=run('status','first');assert 'model_resolution' not in raw_view
    status=run('status','first','--resolve-model')
    assert status['model_override']=={'provider':'example','spec':raw}
    assert status['metadata']==raw_view['metadata']
    assert status['model_resolution']['description']=={'raw':raw}
    assert status['model_resolution']['provenance']['source']=='file'
    unit=status['unit_model'];assert unit['status']=='conflict' and unit['model_resolution'] is None
    assert [m['model_resolution']['status'] for m in unit['members']]==['valid','invalid']
    context=run('status','first','--context','--resolve-model')
    assert len(context['members'])==2 and context['members'][1]['model_resolution']['status']=='invalid'
    inventory=run('status','--all','--sort','id','--limit','1','--resolve-model')
    assert inventory['matched']==3 and inventory['displayed']==1
    assert inventory['items'][0]['model_resolution']['description']=={'raw':raw}
    nxt=run('next','--resolve-model');assert nxt['task']=='01.01'
    assert nxt['model_resolution']['status']=='valid'
    assert run('next','--id',plain=True)=='01.01\n'
    assert run('next','--id','--resolve-model',expected=2)['code']=='invalid_arguments'
    assert snapshot()==before, 'inspection wrote project files'
    selected=run('select','first','--resolve-model')
    assert selected['current']['task']=='01.01' and selected['unit_model']['status']=='conflict'
    before=snapshot()
    forecast=run('plan','--next','1','--resolve-model')
    assert forecast['current']['model_resolution']['status']=='valid'
    assert forecast['forecast'][0]['tasks']==['01.01','01.02']
    ready=run('plan','--ready','--resolve-model')
    assert ready[0]['unit_model']['members'][1]['model_resolution']['status']=='invalid'
    assert snapshot()==before
    run('remove','01.03')
    archived=run('status','01.03','--resolve-model')
    assert archived['unit_model'] is None and archived['model_resolution']['status']=='unvalidated'
    run('done','01.01','-m','Actual execution evidence remains separate')
    context=run('status','01.02','--context','--resolve-model')
    assert context['unit_model']['members'][0]['complete']
    assert context['model_resolution']['status']=='invalid'
    before=snapshot()
    plain=run('status','01.02','--resolve-model',plain=True)
    assert 'Model resolution' in plain and 'invalid_model_spec' in plain
    assert snapshot()==before
    run('check','--generated','--strict-evidence')
    for name in ['TASKS.md','TODO.md','DONE.md','task-state.json']:
        assert 'model_resolution' not in (project/name).read_text(), name
    return dict(passed=True, records=records, commands=len(records), exact_text=True,
                scheduling_unchanged=True, no_persisted_resolution=True,
                inventory_scoped=True, archived_requests=True)
