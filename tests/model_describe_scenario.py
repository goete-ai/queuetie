"""16.03 public no-tracker workflow shared by source, wrapper and installed wheel."""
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
 description_schema="example.standalone.v1"
 def parse_model_spec(self, raw_spec, *, config):
  print("PARSE NOISE")
  if raw_spec == "invalid": raise InvalidModelSpecError("invalid \\x1b[31m\\u202e spec")
  if raw_spec == "crash": raise RuntimeError("DO NOT EXPOSE PRIVATE CRASH TEXT")
  if raw_spec == "badresult": return object()
  if raw_spec == "hang":
   import time
   time.sleep(30)
  return ModelSpecResult({"raw":raw_spec,"mode":config.get("mode")},
   diagnostics=(Diagnostic("notice", "local \\x1b[31m\\u202e inspection", "warning"),))
plugin=Plugin()
'''


def snapshot(root):
    """Include names, modes, bytes and mtimes, including directories/hidden files."""
    paths = [Path(root), *Path(root).rglob('*')]
    return {str(p.relative_to(root)): (p.stat().st_mode, p.stat().st_mtime_ns,
                                     p.read_bytes() if p.is_file() else None) for p in paths}


def run_scenario(command, root, *, env=None):
    root = Path(root); root.mkdir(parents=True, exist_ok=False)
    cwd = root/'not a project'; cwd.mkdir(mode=0o700)
    home = root/'home'; home.mkdir(mode=0o700)
    plugins = home/'config/queuetie/providers'; plugins.mkdir(parents=True, mode=0o700)
    (plugins/'example.py').write_text(PLUGIN, encoding='utf-8')
    config = plugins.parent/'queuetie.toml'
    config.write_text('schema=1\n[providers.discovery]\ninclude_entry_points=false\n'
                      '[providers.settings.example]\nmode="user"\n', encoding='utf-8')
    project = root/'explicit context'; project.mkdir(mode=0o700)
    (project/'queuetie.toml').write_text('schema=1\n[providers.settings.example]\nmode="project"\n')
    environment = dict(os.environ if env is None else env, HOME=str(home),
        XDG_CONFIG_HOME=str(home/'config'), XDG_STATE_HOME=str(home/'state'))
    records = []

    def run(*args, expected=0, data=None, human=False, readonly=True):
        before = snapshot(root) if readonly else None
        argv = [*map(str, command), *map(str, args), *([] if human else ['--json'])]
        p = subprocess.run(argv, cwd=cwd, env=environment, input=data, capture_output=True, timeout=60)
        row = dict(argv=argv, cwd=str(cwd), exit_code=p.returncode, expected=expected,
                   stdout=p.stdout.decode('utf-8'), stderr=p.stderr.decode('utf-8'),
                   readonly=readonly, input_hex=None if data is None else data.hex())
        records.append(row)
        assert p.returncode == expected, row
        assert not (p.stderr if expected == 0 else p.stdout), row
        if readonly:
            assert snapshot(root) == before, ('read-only command wrote files', row)
        assert b'IMPORT NOISE' not in p.stdout and b'PARSE NOISE' not in p.stdout, row
        if human:
            assert b'\x1b' not in p.stdout + p.stderr and '\u202e' not in (p.stdout+p.stderr).decode(), row
            return (p.stdout if expected == 0 else p.stderr).decode()
        payload = json.loads(p.stdout if expected == 0 else p.stderr)
        assert payload['ok'] == (expected == 0) and payload['exit_code'] == expected, row
        assert payload['command'] == ('providers' if 'providers' in args else 'model'), row
        return payload['data'] if expected == 0 else payload['error']

    def describe(*args, **kwargs):
        return run('model', 'describe', '--provider', 'example', *args, **kwargs)

    unknown = run('model','describe','--provider','absent','--spec','opaque')
    assert unknown['model_resolution']['reason'] == 'provider_missing'
    error = run('model','describe','--provider','absent','--spec','opaque','--strict',expected=2)
    assert error['code'] == 'model_validation_failed'
    assert error['details']['model_override'] == unknown['model_override']
    assert describe('--spec','model')['model_resolution']['reason'] == 'provider_untrusted'
    assert not (home/'state').exists(), 'inspection created a trust store'
    review = run('providers','--no-project','show','example','--review')
    run('providers','--no-project','approve','example','--candidate',review['artifact']['identity']['candidate_id'],
        '--fingerprint',review['artifact']['fingerprint'],readonly=False)
    raw = '\ufeff  caf\u00e9\r\nline\t${HOME}  '
    valid = describe('--spec',raw,'--strict')
    assert set(valid) == {'model_override','model_resolution'}
    assert valid['model_override'] == {'provider':'example','spec':raw}
    assert valid['model_resolution']['description'] == {'raw':raw,'mode':'user'}
    assert valid['model_resolution']['provenance']['source'] == 'file'
    assert describe('--spec-file','-',data=raw.encode())['model_override']['spec'] == raw
    path = cwd/'spec.txt'; path.write_bytes(raw.encode())
    assert describe('--spec-file',path)['model_resolution']['description']['raw'] == raw
    assert describe('--spec','invalid')['model_resolution']['status'] == 'invalid'
    error = describe('--spec','invalid','--strict',expected=2)
    assert error['details']['model_resolution']['status'] == 'invalid'
    error = describe('--spec','crash','--strict',expected=2)
    assert error['details']['model_resolution']['status'] == 'plugin_error'
    assert 'DO NOT EXPOSE PRIVATE CRASH TEXT' not in json.dumps(error)
    # Even when the CWD is inside a project, it is not an implicit trust/config input.
    (cwd/'queuetie.toml').write_text('malformed ambient project config')
    assert describe('--spec','model')['model_resolution']['description']['mode'] == 'user'
    assert describe('--root',project,'--spec','model')['model_resolution']['reason'] == 'provider_untrusted'
    review = run('--root',project,'providers','show','example','--review')
    run('--root',project,'providers','approve','example','--candidate',review['artifact']['identity']['candidate_id'],
        '--fingerprint',review['artifact']['fingerprint'],readonly=False)
    assert describe('--root',project,'--spec','model','--strict')['model_resolution']['description']['mode'] == 'project'
    assert describe('--spec','model','--strict')['model_resolution']['description']['mode'] == 'user'
    # Public structural errors do not resolve, create state, or silently trim text.
    assert describe('--spec-file','-',data=b'\xff',expected=2)['code'] == 'invalid_data'
    assert describe('--spec-file','-',data=b'x'*16385,expected=2)['code'] == 'invalid_data'
    assert describe('--spec-file','-',data=b'x'*16384)['model_resolution']['status'] == 'valid'
    assert describe('--spec','  ',expected=2)['code'] == 'invalid_data'
    assert describe('--spec','x','--spec-file','-',expected=2)['code'] == 'invalid_arguments'
    assert 'Model resolution' in describe('--spec',raw,human=True)
    assert 'invalid_model_spec' in describe('--spec','invalid','--strict',expected=2,human=True)
    assert 'model_override' in describe('--spec','model','--strict',human=False)
    assert not any(p.name in {'TASKS.md','TODO.md','DONE.md','task-state.json','task-policy.json','.task-state.lock'}
                   for p in root.rglob('*')), 'standalone workflow created tracker files'
    return dict(passed=True, commands=len(records), records=records, no_tracker_created=True,
                exact_utf8=True, all_inspections_readonly=True, explicit_project_only=True,
                strict_error_details=True, approval_writes_only=True)
