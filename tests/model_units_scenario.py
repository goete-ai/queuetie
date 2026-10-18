"""13.06 public-command acceptance shared by source, wrapper and installed wheel."""
from __future__ import annotations
import json
import os
from pathlib import Path
import subprocess

from model_lifecycle_scenario import GUARD


def run_scenario(command, root, *, env=None, startup_directory=None):
    root = Path(root)
    root.mkdir(parents=True, exist_ok=False)
    environment = dict(os.environ if env is None else env)
    guard = root.parent / (root.name + ' startup guard')
    guard.mkdir()
    hook = (Path(startup_directory) if startup_directory is not None else guard) / 'sitecustomize.py'
    assert not hook.exists(), 'never overwrite a startup hook'
    hook.write_text(GUARD, encoding='utf-8')
    environment['PYTHONPATH'] = str(guard) + (os.pathsep + environment['PYTHONPATH'] if environment.get('PYTHONPATH') else '')
    seen, attempted = guard/'seen', guard/'attempted'
    environment.update(QUEUETIE_TEST_GUARD_SEEN=str(seen), QUEUETIE_TEST_PROVIDER_ATTEMPT=str(attempted))
    records = []

    def run(*args, expected=0, human=False, raw=None):
        argv = [*map(str, command), '--root', str(root), *args, *([] if human else ['--json'])]
        result = subprocess.run(argv, cwd=root, env=environment, input=raw, capture_output=True, timeout=90)
        row = dict(argv=argv, exit_code=result.returncode, expected=expected,
                   stdout=result.stdout.decode('utf-8'), stderr=result.stderr.decode('utf-8'))
        records.append(row)
        assert result.returncode == expected, row
        assert seen.is_file() and not attempted.exists(), 'provider guard bypassed/triggered'
        if expected == 0:
            bootstrap = ('queuetie: creating virtual environment at ' +
                         str(Path(startup_directory).parent.resolve()/'.venv') + '\n') if startup_directory else None
            assert not row['stderr'] or len(records)==1 and row['stderr']==bootstrap, row
        else:
            assert not row['stdout'], row
        text = row['stdout'] if expected == 0 else row['stderr']
        if human:
            return text
        envelope = json.loads(text)
        assert envelope['schema_version']==1 and envelope['ok']==(expected==0) and envelope['exit_code']==expected, row
        return envelope['data'] if expected==0 else envelope['error']

    def snapshot():
        return {str(p.relative_to(root)):(p.read_bytes(), p.stat().st_mtime_ns, p.stat().st_mode)
                for p in root.rglob('*') if p.is_file() and not p.name.endswith('.lock')}

    spec = '  opaque café\u0301 🧠\r\n\t<!-- task: -->\x1b[31m\u202e  '
    a = {'provider':'codex', 'spec':spec}
    b = {'provider':'codex', 'spec':spec+' '}
    try:
        run('init','--tasks-file','planning/All Tasks.md','--todo-file','views/Queue.md',
            '--done-file','history/Journal.md','--optional-group','90')
        # 16.01: this structural-only regression explicitly avoids provider work.
        with (root/'queuetie.toml').open('a', encoding='utf-8') as settings:
            settings.write('\n[providers]\nauthoring_policy="skip"\n')
        plugins = root/'.queuetie/providers'
        plugins.mkdir(parents=True)
        (plugins/'codex.py').write_text("raise RuntimeError('never execute during aggregation')\n")
        run('add','01.01','--title','First','--aliases','first','--unit','together')
        assert run('status','first')['unit_model']['status']=='delegate'
        run('edit','first','--model-provider','codex','--model-spec-file','-',raw=spec.encode('utf-8'))
        assert run('status','first')['unit_model']['status']=='uniform'
        run('add','01.02','--title','Second','--unit','together')
        assert run('status','first')['unit_model']['status']=='mixed'
        run('edit','01.02','--model-provider','codex','--model-spec-file','-',raw=spec.encode('utf-8'))
        assert run('status','first')['unit_model']['model_override']==a
        run('edit','01.02','--model-provider','codex','--model-spec-file','-',raw=(spec+' ').encode('utf-8'))
        status = run('status','first')
        expected = {'status':'conflict','model_override':None,'members':[
            {'task':'01.01','complete':False,'model_override':a},
            {'task':'01.02','complete':False,'model_override':b}]}
        assert status['unit_model']==expected and status['status']=='ready'
        before = snapshot()
        assert run('status','first','--context')['unit_model']==expected
        assert run('plan')['forecast'][0]['unit_model']==expected
        assert run('plan','--ready')[0]['unit_model']==expected
        assert run('next')['unit_model']==expected
        assert run('plan','--id',human=True)=='01.01\n'
        assert run('next','--id',human=True)=='01.01\n'
        for args in (('status','first'),('status','first','--context'),('plan',),('plan','--ready'),('next',)):
            text = run(*args,human=True)
            assert 'conflict' in text and '\x1b' not in text and '\u202e' not in text
        assert snapshot()==before, 'inspection mutated project'
        selected = run('select','first')
        assert selected['unit_model']==expected and selected['model_override']==a
        assert 'unit_model' not in selected['current']
        assert run('plan')['current']['unit_model']==expected
        cleared = run('select','--clear')
        assert cleared['unit_model'] is None and cleared['model_override'] is None
        run('defer','01.02','--reason','Review remains external')
        deferred = run('next',expected=2)
        assert deferred['details']['selection_status']=='deferred'
        fallback = run('plan')['forecast'][0]
        assert fallback['fallback'] and fallback['unit_model']==expected
        run('undefer','01.02')
        run('done','first','--message','Measured work, not an inferred model invocation.')
        expected['members'][0]['complete']=True
        partial = run('plan')['forecast'][0]
        assert partial['tasks']==['01.02'] and partial['unit_model']==expected
        assert run('next')['task']=='01.02'
        assert run('status','first')['unit_model']==expected
        run('edit','01.02','--clear-unit')
        assert run('status','01.02')['unit_model']['model_override']==b
        run('edit','01.02','--unit','together')
        assert run('status','01.02')['unit_model']==expected
        run('reopen','first','--reason','Recheck completed member')
        expected['members'][0]['complete']=False
        assert run('status','first')['unit_model']==expected
        run('add','02.01','--title','Parent','--model-provider','claude','--model-spec','parent-only')
        run('add','02.02','--title','Child','--parent','02.01')
        run('add','G02.1','--title','Gate','--model-provider','grok','--model-spec','gate-only')
        run('add','--sequence','delivery','--title','Delivery','--items','02.01','02.02','G02.1')
        sequence = run('status','--sequence','delivery')
        assert 'unit_model' not in sequence
        assert [r['unit_model']['status'] for r in sequence['members']]==['uniform','delegate','uniform']
        run('add','90.01','--title','Optional','--model-provider','kimi','--model-spec','opaque')
        run('add','90.02','--title','Other optional','--model-provider','deepseek','--model-spec','opaque')
        assert run('status','90.01')['status']=='excluded'
        assert run('status','90.01')['unit_model']['status']=='uniform'
        run('check','--generated','--strict-evidence')
        assert 'opaque' not in (root/'history/Journal.md').read_text(), 'request fabricated execution evidence'
        assert 'unit_model' not in json.loads((root/'task-state.json').read_text()), 'derived report persisted'
        return {'passed':True,'provider_guard_active':True,'all_aggregates':True,
                'partial_completion_retains_members':True,'scheduling_and_selection_unchanged':True,
                'commands':records}
    finally:
        hook.unlink(missing_ok=True)
