"""13.05 public-command scenario shared by source, wrapper and installed wheel."""
from __future__ import annotations
import html
import json
import os
from pathlib import Path
import re
import stat
import subprocess

from model_lifecycle_scenario import GUARD


def run_scenario(command, root, *, env=None, startup_directory=None):
    root = Path(root)
    root.mkdir(parents=True, exist_ok=False)
    environment = dict(os.environ if env is None else env)
    guard = root.parent / (root.name + ' startup guard')
    guard.mkdir()
    hook = (Path(startup_directory) if startup_directory is not None else guard) / 'sitecustomize.py'
    assert not hook.exists(), 'never replace an existing startup hook'
    hook.write_text(GUARD, encoding='utf-8')
    environment['PYTHONPATH'] = str(guard) + (os.pathsep + environment['PYTHONPATH'] if environment.get('PYTHONPATH') else '')
    seen, attempted = guard / 'seen', guard / 'attempted'
    environment.update(QUEUETIE_TEST_GUARD_SEEN=str(seen), QUEUETIE_TEST_PROVIDER_ATTEMPT=str(attempted))
    records = []

    def run(*args, expected=0, human=False, raw=None):
        argv = [*map(str, command), '--root', str(root), *args, *([] if human else ['--json'])]
        result = subprocess.run(argv, cwd=root, env=environment, input=raw,
                                capture_output=True, timeout=90)
        row = dict(argv=argv, exit_code=result.returncode, expected=expected,
                   stdout=result.stdout.decode('utf-8'), stderr=result.stderr.decode('utf-8'))
        records.append(row)
        assert result.returncode == expected, row
        assert seen.is_file() and not attempted.exists(), 'provider guard bypassed/triggered'
        successful = expected in (0, 1)
        if successful:
            bootstrap = ('queuetie: creating virtual environment at ' +
                         str(Path(startup_directory).parent.resolve() / '.venv') + '\n').encode() if startup_directory else None
            assert not result.stderr or len(records) == 1 and result.stderr == bootstrap, row
        else:
            assert not result.stdout, row
        text = row['stdout'] if successful else row['stderr']
        if human:
            return text
        data = json.loads(text)
        assert data['ok'] is successful and data['exit_code'] == expected and data['schema_version'] == 1, row
        return data['data'] if successful else data['error']

    def snapshot():
        return {str(p.relative_to(root)): (p.read_bytes(),p.stat().st_mtime_ns,stat.S_IMODE(p.stat().st_mode))
                for p in root.rglob('*') if p.is_file() and not p.name.endswith('.lock')}

    spec = '  raw-inspection café\u0301 🧠\r\n\t$MODEL\n<!-- task: --> `**[x](y)` <script>&\x1b[31m\x85\u202e  '
    pair = {'provider':'example', 'spec':spec}
    try:
        run('init', '--tasks-file', 'planning/All Tasks.md', '--todo-file', 'views/Queue.md',
            '--done-file', 'history/Journal.md', '--optional-group', '90')
        with (root/'queuetie.toml').open('a', encoding='utf-8') as stream:
            stream.write('\n[views]\npending="views/Pending.md"\ncompleted="views/Completed.md"\ndeferred="views/Deferred.md"\n\n[providers]\nauthoring_policy="skip"\n')
        run('add','01.01','--title','First','--aliases','first','--model-provider','example','--model-spec-file','-',raw=spec.encode())
        run('add','01.02','--title','Second','--parent','first','--requires','first')
        run('add','G01.1','--title','Gate','--model-provider','gate','--model-spec','verify')
        run('add','--sequence','delivery','--title','Delivery','--items','01.01','01.02','G01.1')
        run('add','02.01','--title','Retired','--model-provider','other','--model-spec','retired')
        run('remove','02.01')
        run('add','03.01','--title','Complete','--model-provider','example','--model-spec','finished-request')
        run('done','03.01','--message','Evidence explicitly supplied by the user.')
        run('add','90.01','--title','Optional','--model-provider','uninstalled','--model-spec','opaque')
        canonical = root/'planning/All Tasks.md'
        text = canonical.read_text(encoding='utf-8')
        match = re.search(r'<!-- task:\s*(\{.*?\})\s*-->',text)
        metadata = json.loads(match[1]); metadata['model_override']={'provider':'changed','spec':'different'}
        encoded = json.dumps(metadata,ensure_ascii=True).replace('<','\\u003c').replace('>','\\u003e')
        incoming = guard/'incoming.md'
        incoming.write_text(text[:match.start(1)]+encoded+text[match.end(1):],encoding='utf-8')
        before = snapshot()
        status = run('status','first')
        assert status['model_override'] == pair
        assert run('status','01.02')['model_override'] is None
        inventory = run('status','--model-provider','example','--model-provider','other','--sort','id','--limit','2')
        assert inventory['matched'] == 3 and inventory['displayed'] == 2 and inventory['next_offset'] == 2
        assert [r['task'] for r in inventory['items']] == ['01.01','02.01']
        assert run('status','--no-model')['items'][0]['task'] == '01.02'
        assert run('status','--model-provider','missing')['items'] == []
        assert run('status','--model-provider','Bad',expected=2)['code'] == 'invalid_arguments'
        assert run('status','--no-model','--model-provider','example',expected=2)['code'] == 'invalid_arguments'
        assert run('status','first','--has-model',expected=2)['code'] == 'invalid_arguments'
        assert run('status','first','--context')['members'][0]['model_override'] == pair
        assert run('status','first','--context')['sequence_context']['gate']['model_override'] == {'provider':'gate','spec':'verify'}
        assert run('status','--tree')['items'][0]['model_override'] == pair
        assert run('status','--sequence','delivery')['members'][0]['model_override'] == pair
        assert run('status','first','--dependencies')['model_override'] == pair
        assert run('status','02.01','--history')['model_override'] == {'provider':'other','spec':'retired'}
        assert run('next')['model_override'] == pair
        assert run('next','--id',human=True) == '01.01\n'
        assert run('plan','--id',human=True) == '01.01\n'
        diff = run('compare',str(incoming),expected=1)
        assert diff['metadata_changes'] == [{'task':'01.01','fields':{'model_override':{'local':pair,'incoming':metadata['model_override']}}}]
        assert diff['definition_changes'] == []
        preview = run('edit','first','--clear-model','--dry-run')
        assert preview['fields']['01.01'] == {'model_override':{'before':pair,'after':None}}
        changed = {f['path']:f['changed'] for f in preview['files']}
        assert changed['views/Queue.md'] and changed['views/Pending.md']
        for args in [('status','--all'),('status','first'),('status','first','--context'),('status','--tree')]:
            shown = run(*args,human=True)
            assert 'example' in shown and '\x1b' not in shown and '\x85' not in shown and '\u202e' not in shown
        escaped = 'example ' + json.dumps(spec,ensure_ascii=True)
        assert escaped in html.unescape((root/'views/Pending.md').read_text(encoding='utf-8'))
        assert escaped in html.unescape((root/'views/Queue.md').read_text(encoding='utf-8'))
        assert 'finished-request' in (root/'views/Completed.md').read_text(encoding='utf-8')
        assert 'uninstalled' in (root/'views/Deferred.md').read_text(encoding='utf-8')
        run('check','--generated','--strict-evidence')
        assert snapshot() == before, 'read or preview changed managed files'
        run('edit','first','--clear-model')
        assert run('status','first')['model_override'] is None
        assert escaped not in html.unescape((root/'views/Pending.md').read_text(encoding='utf-8'))
        run('check','--generated','--strict-evidence')
        return dict(passed=True,provider_guard_active=seen.is_file() and not attempted.exists(),
                    reads_preserved_bytes_modes_mtimes=True,exact_specs_in_full_views=True,commands=records)
    finally:
        hook.unlink(missing_ok=True)
