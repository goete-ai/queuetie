"""15.06: same native-config/trusted-worker workflow in each installation mode."""
from pathlib import Path
import json
import os
import subprocess

DRIVER = r'''
import contextlib, importlib, io, json, os, sys
from pathlib import Path
from unittest.mock import patch
from queuetie.config import Config
from queuetie.cli import main
from queuetie.provider_configuration import capture_provider_configuration
from queuetie.configuration_schema import ProviderConfigurationError
from queuetie.provider_artifacts import capture_artifact
from queuetie.provider_trust import UserTrustStore
from queuetie import provider_configuration as module
root=Path(sys.argv[1]).resolve(); root.chmod(0o700)
project=root/'project';project.mkdir(mode=0o700)
plugins=project/'plugins';plugins.mkdir(mode=0o700)
user=root/'user';user.mkdir(mode=0o700)
config_home=user/'config'; config_home.mkdir(mode=0o700)
user_dir=config_home/'queuetie';user_dir.mkdir(mode=0o700)
user_file=user_dir/'queuetie.toml'
user_file.write_text('schema=1\n[providers]\nauthoring_policy="required"\n[providers.limits]\ntimeout_seconds=8\n[providers.settings.example]\nshared="user"\nuser_only=1\n')
user_file.chmod(0o600)
project_file=project/'queuetie.toml'
raw='schema=1\n[providers.discovery]\ndirectories=["plugins"]\ninclude_user=false\ninclude_entry_points=false\n[providers.settings.example]\nshared="project"\nproject_only=2\n[providers.settings.unrelated]\ninvalid_semantics="never interpreted"\n[providers.limits]\ntimeout_seconds=2\n'
project_file.write_text(raw)
provider=plugins/'example.py'
provider.write_text('from queuetie.provider_api import ModelSpecResult, InvalidProviderConfigError\n'
 'class Plugin:\n api_version=1\n provider_id="example"\n plugin_version="1"\n description_schema="example.config.v1"\n'
 ' def parse_model_spec(self, raw_spec, *, config):\n'
 '  if config.get("shared") == "bad": raise InvalidProviderConfigError("unsupported shared setting")\n'
 '  return ModelSpecResult({"raw":raw_spec,"settings":dict(config)})\n'
 'plugin=Plugin()\n')
provider.chmod(0o600)
env={'HOME':str(user),'XDG_CONFIG_HOME':str(config_home),'API_KEY':'NOT-FORWARDED'}
cases=[]
def forbidden(*a,**k):raise AssertionError('provider code must not load during native configuration')
with patch.object(importlib,'import_module',side_effect=forbidden):
 cfg=Config.load(project)
 capture=capture_provider_configuration(project=cfg,environment=env,invocation={'settings':{'example':{'shared':'invocation'}},'limits':{'timeout_seconds':3}})
 assert 'example' not in sys.modules
assert capture.authoring_policy=='required' and capture.limits.timeout_seconds==3
assert capture.user_ceilings.timeout_seconds==8
assert capture.for_provider('example')=={'shared':'invocation','user_only':1,'project_only':2}
assert capture.for_provider('missing')=={}
cases.append('native-layer-precedence-no-code')
assert 'NOT-FORWARDED' not in json.dumps(capture.as_dict())
assert 'unrelated' not in capture.worker_options('example')['config']
cases.append('provider-scoped-explicit-data-no-environment')
discovered=capture.discover()
assert len([r for r in discovered.roots if r.required and r.source=='bundled'])==1
registry=capture.registry(discovered)
candidate,=[c for c in registry.candidates if c.provider_id=='example']
assert not candidate.trusted
cases.append('mandatory-bundled-and-no-implicit-trust')
artifact=capture_artifact(candidate,project_root=project)
store=UserTrustStore(user/'state',project)
assert not store.inspect(artifact).trusted
store.approve(artifact)
selected=capture.registry(discovered,trust_assertions=[store.inspect(artifact).registry_assertion()]).select('example')
assert selected.candidate.candidate_id==candidate.candidate_id
capture.assert_current()
pair={'provider':'example','spec':'\ufeff Ω\r\n${LITERAL}'}
result=store.authorize(artifact).execute(model_override=pair,**capture.worker_options('example'))
capture.assert_current()
assert result.resolution.status=='valid',result
assert result.resolution.description=={'raw':pair['spec'],'settings':capture.for_provider('example')}
cases.append('selected-authorized-worker-exact-settings')
bad=capture_provider_configuration(project=cfg,environment=env,invocation={'settings':{'example':{'shared':'bad'}}})
result=store.authorize(artifact).execute(model_override=pair,**bad.worker_options('example'))
assert result.resolution.status=='plugin_error' and result.resolution.reason=='invalid_provider_config'
assert result.resolution.model_override==pair
cases.append('selected-semantic-error-distinct-from-structure')
for change in ({'limits':{'timeout_seconds':9}},{'trust_all':True},{'settings':{'example':{'api_key':'NO-ECHO'}}}):
 try:capture_provider_configuration(project=cfg,environment=env,invocation=change)
 except ProviderConfigurationError as e:assert e.code=='provider_configuration_failed' and 'NO-ECHO' not in str(e)
 else:raise AssertionError('unsafe config accepted')
cases.append('ceilings-and-authority-and-credential-rejection')
old=capture.settings_fingerprint('example')
user_file.write_text(user_file.read_text()+'# capture changed\n')
try:capture.assert_current()
except ProviderConfigurationError as e:assert e.code=='conflict'
else:raise AssertionError('stale config accepted')
assert capture.settings_fingerprint('example')==old
cases.append('captured-settings-stable-change-detected')
# Ordinary CLI still validates project structure but never opens user config or
# loads candidates. It does not implement the later 16.01 authoring policies.
user_file.write_text('malformed user config @@@')
from queuetie import provider_discovery
for args in (['init'],['add','01.01','--title','Configured','--model-provider','missing','--model-spec','raw','--model-validation','skip'],
             ['status','01.01'],['plan'],['sync'],['check','--generated']):
 out=io.StringIO();err=io.StringIO()
 with patch.object(provider_discovery,'discover_providers',side_effect=forbidden),patch.object(UserTrustStore,'inspect',side_effect=forbidden),contextlib.redirect_stdout(out),contextlib.redirect_stderr(err):
  assert main(['--root',str(project),*args,'--json'])==0,err.getvalue()
 assert json.loads(out.getvalue())['ok']
assert project_file.read_text()==raw
cases.append('ordinary-cli-provider-free-and-source-preserved')
print(json.dumps({'passed':True,'cases':cases,'origin':module.__file__,'interpreter':sys.executable,'settings_fingerprint':old,'selected_config_failure':True,'provider_isolation':True,'ordinary_cli_provider_free':True}))
'''


def run_scenario(python, root, *, env=None):
    root = Path(root); root.mkdir(parents=True, exist_ok=False, mode=0o700)
    env = dict(os.environ if env is None else env)
    env.update(PIP_NO_INDEX='1', PYTHONDONTWRITEBYTECODE='1', PYTHONNOUSERSITE='1')
    result = subprocess.run([str(python), '-B', '-c', DRIVER, str(root)], cwd=root,
        env=env, text=True, encoding='utf-8', capture_output=True, timeout=90)
    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stderr == '', result.stderr
    report = json.loads(result.stdout)
    assert report['passed'] and len(report['cases']) == 8, report
    return report
