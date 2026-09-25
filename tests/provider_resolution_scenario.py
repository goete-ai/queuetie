"""14.05: identical all-origin, real-wheel resolver workflow for each install mode."""
from pathlib import Path
import json
import os
import subprocess
import sys

DRIVER = r'''
import contextlib, importlib, io, json, os, subprocess, sys
from pathlib import Path
from unittest.mock import patch
from queuetie.config import Config
from queuetie.cli import main
from queuetie.tracker import Tracker
from queuetie.provider_artifacts import capture_artifact
from queuetie.provider_configuration import capture_provider_configuration
from queuetie.provider_discovery import bundled_provider_directory
from queuetie.provider_resolution import ProviderResolver
from queuetie.provider_trust import UserTrustStore
from queuetie import provider_resolution as module
root=Path(sys.argv[1]).resolve(); root.chmod(0o700)
project=root/'project'; project.mkdir(mode=0o700)
plugins=project/'plugins'; plugins.mkdir(mode=0o700)
user=root/'user'; user.mkdir(mode=0o700)
store=UserTrustStore(user/'state',project)
project_config=project/'queuetie.toml'
raw='schema=1\n[providers.discovery]\ninclude_user=false\ninclude_entry_points=true\ndirectories=["plugins"]\n[providers.settings.qtresolve_demo]\nprofile="project"\n'
project_config.write_text(raw)
def config(extra=''):
 if extra:project_config.write_text(raw+extra)
 return capture_provider_configuration(project=Config.load(project),load_user=False)
cfg=config(); resolver=ProviderResolver(cfg,store)
provider='qtresolve_demo'; pair={'provider':provider,'spec':'\ufeff  Ω\r\n${LITERAL}'}
cases=[]
def checked(r,status='valid',reason=None):
 assert r.resolution.status==status and r.resolution.reason==reason,r.to_dict()
 assert r.resolution.model_override==pair,r.to_dict()
 if status!='valid':assert r.resolution.description is None
 return r
blocked=[]
def forbidden(*a,**k):blocked.append('blocked');raise AssertionError('unexpected load/discovery')
with patch.object(type(cfg),'discover',side_effect=forbidden),patch.object(UserTrustStore,'snapshot',side_effect=forbidden):
 assert resolver.resolve(None).resolution.status=='not_applicable'
 checked(resolver.resolve(pair,mode='inspect'),'unchecked','not_requested')
 checked(resolver.resolve(pair,mode='skip'),'unchecked','validation_skipped')
try:forbidden()
except AssertionError:pass
assert blocked==['blocked'];cases.append('absent-inspect-skip-no-discovery-positive-control')
missing=resolver.resolve({'provider':'no_implementation_exists','spec':'raw'})
assert missing.resolution.reason=='provider_missing'
checked(resolver.resolve(pair),'unvalidated','provider_untrusted')
assert not store.directory.exists()
cases.append('missing-and-untrusted-no-store-creation')
registry=cfg.registry(cfg.discover())
candidate,=[c for c in registry.candidates if c.provider_id==provider]
artifact=capture_artifact(candidate,project_root=project)
with patch.object(importlib,'import_module',side_effect=forbidden),patch.object(subprocess,'Popen',side_effect=forbidden):store.approve(artifact)
r=checked(resolver.resolve(pair))
assert r.provenance['source']=='entry_point' and r.provenance['artifact']==artifact.as_dict()
assert r.resolution.description=={'raw':pair['spec'],'helper':'reviewed','profile':'project'}
assert 'qtresolve_provider' not in sys.modules
cases.append('installed-selected-worker-and-dependency-provenance')
helper=Path(artifact.identity['root'])/'qtresolve_provider/helper.py';old=helper.read_bytes()
try:
 helper.write_text('VALUE="new"\n')
 checked(resolver.resolve(pair),'plugin_error','provider_artifact_error')
 fresh=capture_artifact(candidate,project_root=project);store.approve(fresh)
 new=checked(resolver.resolve(pair))
 assert new.resolution.description['helper']=='new'
 assert new.provenance['artifact']['fingerprint']!=r.provenance['artifact']['fingerprint']
finally:helper.write_bytes(old)
store.approve(artifact)
cases.append('changed-dependency-needs-new-approval')
local=plugins/'qtresolve_local.py'
local.write_text('from queuetie.provider_api import ModelSpecResult\nclass P:\n api_version=1\n provider_id="qtresolve_local"\n plugin_version="1"\n description_schema="local.v1"\n def parse_model_spec(self,raw_spec,*,config): return ModelSpecResult({"raw":raw_spec})\nplugin=P()\n');local.chmod(0o600)
local_candidate,=[c for c in cfg.registry(cfg.discover()).candidates if c.provider_id=='qtresolve_local']
store.approve(capture_artifact(local_candidate,project_root=project))
local_result=resolver.resolve({'provider':'qtresolve_local','spec':'local'})
assert local_result.resolution.status=='valid' and local_result.provenance['source']=='file'
cases.append('project-file-origin-resolved')
bundle=bundled_provider_directory()/'qtresolve_builtin.py'
broken=bundled_provider_directory()/'qtresolve_unrelated.py'
try:
 assert not bundle.exists() and not broken.exists()
 bundle.write_text(local.read_text().replace('qtresolve_local','qtresolve_builtin'))
 broken.write_text('raise RuntimeError("must not be imported")\n')
 builtin=resolver.resolve({'provider':'qtresolve_builtin','spec':'builtin'})
 assert builtin.resolution.status=='valid',builtin.to_dict()
 assert builtin.provenance['source']=='bundled'
 assert builtin.provenance['authorization']['scope']=='bundled_installation'
 assert not any(p['artifact']['identity']['source']=='bundled' for p in store.snapshot()['approvals'].values())
 cases.append('bundled-installation-trust-no-external-approval')
 checked(resolver.resolve(pair))
 assert 'qtresolve_unrelated' not in sys.modules
 cases.append('unrelated-broken-provider-not-loaded')
 duplicate=plugins/'qtresolve_demo.py';duplicate.write_text(local.read_text().replace('qtresolve_local','qtresolve_demo'))
 dup,=[c for c in cfg.registry(cfg.discover()).candidates if c.provider_id==provider and c.source=='file']
 store.approve(capture_artifact(dup,project_root=project))
 checked(resolver.resolve(pair),'plugin_error','provider_ambiguous')
 cfg=config('\n[providers.bindings]\nqtresolve_demo='+json.dumps(candidate.candidate_id)+'\n')
 resolver=ProviderResolver(cfg,store)
 bound=checked(resolver.resolve(pair));assert bound.provenance['selection']['binding']['source']=='project'
 assert bound.provenance['source']=='entry_point'
 cases.append('duplicate-ambiguity-and-native-binding')
 bad=resolver.resolve({'provider':provider,'spec':'bad'})
 assert bad.resolution.status=='invalid' and bad.resolution.reason=='invalid_model_spec'
 assert bad.resolution.description is None
 store.revoke(artifact)
 checked(resolver.resolve(pair),'unvalidated','provider_untrusted')
 store.approve(artifact)
 cases.append('spec-rejection-and-revocation-without-fallback')
 # Model requests on actual tasks and standalone strings use the same service.
 def cli(args):
  out=io.StringIO();err=io.StringIO()
  with contextlib.redirect_stdout(out),contextlib.redirect_stderr(err):
   code=main(['--root',str(project),*args,'--json'])
  assert code==0,err.getvalue()
  return json.loads(out.getvalue())
 cli(['init']);cli(['add','01.01','--title','Requested','--model-provider',provider,'--model-spec',pair['spec'],'--model-validation','skip'])
 before={p.name:p.read_bytes() for p in project.iterdir() if p.is_file()}
 addressed=resolver.resolve_task(Tracker(project).tasks['01.01'])
 checked(addressed)
 assert addressed.resolution.to_dict()==resolver.resolve(pair).resolution.to_dict()
 assert before=={p.name:p.read_bytes() for p in project.iterdir() if p.is_file()}
 cases.append('captured-task-and-standalone-no-publication')
 for args in (['status','01.01'],['plan'],['sync'],['check','--generated'],['done','01.01','-m','evidence'],['edit','01.01','--title','Renamed']):
  with patch.object(ProviderResolver,'resolve',side_effect=forbidden),patch.object(type(cfg),'discover',side_effect=forbidden):cli(args)
 assert blocked==['blocked'];cases.append('ordinary-tracker-provider-free')
 project_config.write_text(project_config.read_text()+'# changed after capture\n')
 stale=resolver.resolve(pair)
 assert stale.resolution.status=='plugin_error' and stale.resolution.reason=='configuration_changed'
 assert stale.resolution.description is None
 cases.append('configuration-freshness-before-return')
 print(json.dumps({'passed':True,'cases':cases,'origin':module.__file__,'interpreter':sys.executable,
  'all_origins':True,'ordinary_cli_provider_free':True,'selected_dependency_fingerprint':r.provenance['artifact']['fingerprint'],
  'provenance':r.provenance,'no_fallback':True}))
finally:
 bundle.unlink(missing_ok=True);broken.unlink(missing_ok=True)
'''


def run_scenario(python, root, *, env=None, builder_python=None):
    root=Path(root);root.mkdir(parents=True,exist_ok=False,mode=0o700)
    env=dict(os.environ if env is None else env)
    env.update(PIP_NO_INDEX='1',PIP_DISABLE_PIP_VERSION_CHECK='1',PYTHONDONTWRITEBYTECODE='1',PYTHONNOUSERSITE='1')
    commands=[]
    def run(argv,cwd=root):
        r=subprocess.run(list(map(str,argv)),cwd=cwd,env=env,text=True,encoding='utf-8',capture_output=True,timeout=120)
        commands.append(dict(argv=list(map(str,argv)),exit_code=r.returncode,stdout=r.stdout,stderr=r.stderr))
        assert r.returncode==0,r.stdout+r.stderr
        return r
    source=root/'plugin source';source.mkdir();wheels=root/'wheels';wheels.mkdir()
    (source/'pyproject.toml').write_text('''[build-system]
requires=["setuptools>=68"]
build-backend="setuptools.build_meta"
[project]
name="qtresolve-provider"
version="1.0"
dependencies=["queuetie>=0.20.1"]
[project.entry-points."queuetie.providers"]
qtresolve_demo="qtresolve_provider:plugin"
[tool.setuptools.package-data]
qtresolve_provider=["*.json"]
''')
    package=source/'qtresolve_provider';package.mkdir()
    (package/'__init__.py').write_text('''from queuetie.provider_api import ModelSpecResult, InvalidModelSpecError
from .helper import VALUE
class P:
 api_version=1
 provider_id="qtresolve_demo"
 plugin_version="1.0"
 description_schema="qtresolve.v1"
 def parse_model_spec(self,raw_spec,*,config):
  if raw_spec=="bad":raise InvalidModelSpecError("invalid")
  return ModelSpecResult({"raw":raw_spec,"helper":VALUE,"profile":config.get("profile")})
plugin=P()
''')
    (package/'helper.py').write_text('VALUE="reviewed"\n')
    (package/'qtresolve_demo.provider.json').write_text(json.dumps({'schema_version':1,'files':['qtresolve_provider/helper.py']}))
    run([builder_python or sys.executable,'-c','from setuptools.build_meta import build_wheel;import sys;build_wheel(sys.argv[1])',wheels],cwd=source)
    wheel,=wheels.glob('*.whl');run([python,'-m','pip','install','--no-index','--no-deps',wheel])
    driver=root/'driver.py';driver.write_text(DRIVER)
    result=run([python,'-B',driver,root]);assert not result.stderr,result.stderr
    report=json.loads(result.stdout)
    assert report['passed'] and len(report['cases'])==12,report
    return dict(report,commands=commands)
