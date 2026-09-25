"""Real installed-wheel trust scenario, reused by source, wrapper and distribution tests."""
from pathlib import Path
import json
import os
import subprocess
import sys

DRIVER = r'''
import contextlib, importlib, io, json, os, subprocess, sys
from pathlib import Path
from unittest.mock import patch
from queuetie import provider_artifacts as artifacts, provider_trust as trust
from queuetie import provider_discovery as discovery, provider_entry_points as ep
from queuetie.provider_registry import build_provider_registry
from queuetie.cli import main
root=Path(sys.argv[1]).resolve(); root.chmod(0o700)
project=root/'project';project.mkdir(mode=0o700)
user=root/'user';user.mkdir(mode=0o700)
store=trust.UserTrustStore(user/'state',project)
provider='qttrust_demo';pair={'provider':provider,'spec':'\ufeff  Ω\r\n${LITERAL}\x1b'};cases=[]
snapshot=discovery.discover_providers(entry_points=ep.capture_entry_points())
candidate,=[c for c in build_provider_registry(snapshot).candidates if c.provider_id==provider]
blocked=[]
def forbidden(*args,**kwargs):blocked.append('blocked');raise AssertionError('code loading forbidden during review')
with patch.object(importlib,'import_module',side_effect=forbidden),patch.object(subprocess,'Popen',side_effect=forbidden):
 a=artifacts.capture_artifact(candidate,project_root=project)
 assert not store.inspect(a).trusted and not (user/'state').exists()
 assert 'qttrust_provider' not in sys.modules
 cases.append('metadata-to-byte-review-no-code')
 store.approve(a);assert store.inspect(a).scope=='pinned_artifact'
 cases.append('user-local-pinned-approval')
assert not blocked
with patch.object(importlib,'import_module',side_effect=forbidden):
 try:__import__('importlib').import_module('qttrust_provider')
 except AssertionError:pass
 else:raise AssertionError('inactive import guard')
assert blocked==['blocked']
selected=build_provider_registry(snapshot,trust_assertions=[store.inspect(a).registry_assertion()]).select(provider)
assert selected.candidate.candidate_id==candidate.candidate_id
cases.append('authorization-is-separate-from-binding')
handle=store.authorize(a)
result=handle.execute(model_override=pair,config={})
assert result.resolution.status=='valid',result
assert result.resolution.description=={'raw':pair['spec'],'helper':'reviewed','resource':42}
cases.append('captured-package-helper-resource-worker')
helper=Path(a.identity['root'])/'qttrust_provider/helper.py';old=helper.read_bytes()
try:
 helper.write_bytes(b'VALUE="changed"\n')
 changed=artifacts.capture_artifact(candidate,project_root=project)
 assert store.inspect(a).reason=='artifact_changed' and not store.inspect(changed).trusted
 try:handle.recheck()
 except trust.ProviderTrustError:pass
 else:raise AssertionError('stale lease allowed')
 cases.append('helper-change-invalidates-pin')
 store.approve(changed)
 assert store.authorize(changed).execute(model_override=pair,config={}).resolution.description['helper']=='changed'
 cases.append('explicit-new-review-new-code')
 store.revoke(changed)
 assert store.inspect(changed).reason=='approval_revoked'
 cases.append('revoke-blocks-next-execution')
finally:helper.write_bytes(old)
other=root/'copied-project';other.mkdir(mode=0o700)
b=artifacts.capture_artifact(candidate,project_root=other)
assert not trust.UserTrustStore(user/'state',other).inspect(b).trusted
(project/'queuetie.toml').write_text('[providers]\ntrust_all=true\n')
assert not store.inspect(a).trusted
cases.append('project-copy-and-self-approval-rejected')
managed=user/'providers';managed.mkdir(mode=0o700)
file=managed/'qttrust_local.py'
file.write_text('from queuetie.provider_api import ModelSpecResult\nclass P:\n api_version=1\n provider_id="qttrust_local"\n plugin_version="1"\n description_schema="local.v1"\n def parse_model_spec(self,raw_spec,*,config):return ModelSpecResult({})\nplugin=P()\n');file.chmod(0o600)
local,=[c for c in build_provider_registry(discovery.discover_providers(additional_roots=[managed])).candidates if c.provider_id=='qttrust_local']
local_artifact=artifacts.capture_artifact(local)
store.trust_directory(managed)
assert store.inspect(local_artifact).scope=='user_directory'
store.revoke(local_artifact)
assert store.inspect(local_artifact).reason=='approval_revoked'
cases.append('visible-directory-policy-and-revoke-mask')
cli=[]
for args in (['init','--json'],['add','01.01','--title','Raw request','--model-provider','missing_provider','--model-spec','opaque','--model-validation','skip','--json'],['status','01.01','--json']):
 output=io.StringIO()
 with patch.object(trust.UserTrustStore,'inspect',side_effect=forbidden),patch.object(discovery,'discover_providers',side_effect=forbidden),contextlib.redirect_stdout(output):
  assert main(['--root',str(root/'tracker'),*args])==0
 assert json.loads(output.getvalue())['ok'];cli.append(args)
assert blocked==['blocked'];cases.append('ordinary-tracker-still-provider-free')
print(json.dumps({'passed':True,'origin':trust.__file__,'interpreter':sys.executable,'cases':cases,'cli':cli,'import_guard_positive_control':True,'captured_dependencies':True,'ordinary_cli_provider_free':True,'review':a.as_dict()}))
'''


def run_scenario(python, root, *, env=None, builder_python=None):
    root = Path(root); root.mkdir(parents=True, exist_ok=False, mode=0o700)
    root.chmod(0o700)
    env = dict(os.environ if env is None else env)
    env.update(PIP_NO_INDEX='1', PIP_DISABLE_PIP_VERSION_CHECK='1', PYTHONDONTWRITEBYTECODE='1', PYTHONNOUSERSITE='1')
    commands = []
    def run(argv, cwd=root):
        result = subprocess.run(list(map(str, argv)), cwd=cwd, env=env, text=True, encoding='utf-8', capture_output=True, timeout=120)
        commands.append(dict(argv=list(map(str, argv)), exit_code=result.returncode, stdout=result.stdout, stderr=result.stderr))
        assert result.returncode == 0, result.stdout + result.stderr
        return result
    source = root/'plugin source'; source.mkdir(); wheels = root/'wheels'; wheels.mkdir()
    (source/'pyproject.toml').write_text('''[build-system]
requires=["setuptools>=68"]
build-backend="setuptools.build_meta"
[project]
name="qttrust-provider"
version="1.0"
dependencies=["queuetie>=0.20.1"]
[project.entry-points."queuetie.providers"]
qttrust_demo="qttrust_provider:plugin"
[tool.setuptools.package-data]
qttrust_provider=["*.json"]
''')
    package = source/'qttrust_provider'; package.mkdir()
    (package/'__init__.py').write_text('''from queuetie.provider_api import ModelSpecResult
from pathlib import Path
import json
from .helper import VALUE
class P:
 api_version=1
 provider_id="qttrust_demo"
 plugin_version="1.0"
 description_schema="qttrust.v1"
 def parse_model_spec(self,raw_spec,*,config):
  return ModelSpecResult({'raw':raw_spec,'helper':VALUE,'resource':json.loads(Path(__file__).with_name('data.json').read_bytes())['number']})
plugin=P()
''')
    (package/'helper.py').write_text('VALUE="reviewed"\n')
    (package/'data.json').write_text('{"number":42}')
    (package/'qttrust_demo.provider.json').write_text(json.dumps({'schema_version':1,'files':['qttrust_provider/helper.py','qttrust_provider/data.json']}))
    run([builder_python or sys.executable,'-c','from setuptools.build_meta import build_wheel; import sys; build_wheel(sys.argv[1])',wheels],cwd=source)
    wheel, = wheels.glob('*.whl'); run([python,'-m','pip','install','--no-index','--no-deps',wheel])
    driver = root/'driver.py'; driver.write_text(DRIVER)
    outcome = run([python,'-B',driver,root]); assert not outcome.stderr, outcome.stderr
    report = json.loads(outcome.stdout)
    assert report['passed'] and len(report['cases']) == 10
    return dict(report, commands=commands)
