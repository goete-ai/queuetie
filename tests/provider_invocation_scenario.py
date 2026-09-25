"""The same real file/installed/bundled invocation workflow in every installation."""
from pathlib import Path
import json
import os
import subprocess
import sys

DRIVER = r'''
import contextlib, io, json, sys
from pathlib import Path
from unittest.mock import patch
from queuetie.cli import main
from queuetie.config import Config
from queuetie.tracker import Tracker
from queuetie.provider_artifacts import capture_artifact
from queuetie.provider_configuration import capture_provider_configuration
from queuetie.provider_discovery import bundled_provider_directory
from queuetie.provider_invocation import InvocationLimits
from queuetie.provider_resolution import ProviderResolver
from queuetie.provider_trust import UserTrustStore, AuthorizedArtifact
from queuetie import provider_invocation as module
root=Path(sys.argv[1]).resolve();root.chmod(0o700)
project=root/'project';project.mkdir(mode=0o700)
plugins=project/'plugins';plugins.mkdir(mode=0o700)
user=root/'user';user.mkdir(mode=0o700)
store=UserTrustStore(user/'state',project)
config_file=project/'queuetie.toml'
base='schema=1\n[providers.discovery]\ninclude_user=false\ninclude_entry_points=true\ndirectories=["plugins"]\n[providers.settings.qtinvoke_demo]\nprofile="one"\n'
config_file.write_text(base)
def configuration():return capture_provider_configuration(project=Config.load(project),load_user=False)
source='from queuetie.provider_api import ModelSpecResult\nclass P:\n api_version=1\n provider_id="qtinvoke_local"\n plugin_version="1"\n description_schema="local.v1"\n def parse_model_spec(self,raw_spec,*,config):return ModelSpecResult({"raw":raw_spec})\nplugin=P()\n'
local=plugins/'qtinvoke_local.py';local.write_text(source);local.chmod(0o600)
bundle=bundled_provider_directory()/'qtinvoke_builtin.py'
assert not bundle.exists()
counts=[];original=AuthorizedArtifact.execute

def execute(handle,**kw):
 counts.append(kw['model_override'].copy())
 return original(handle,**kw)
def valid(report):
 assert report.resolution.status=='valid',report.to_dict()
 return report
cases=[]
try:
 bundle.write_text(source.replace('qtinvoke_local','qtinvoke_builtin'))
 cfg=configuration();resolver=ProviderResolver(cfg,store)
 candidates=cfg.registry(cfg.discover()).candidates
 candidate=next(c for c in candidates if c.provider_id=='qtinvoke_demo')
 artifact=capture_artifact(candidate,project_root=project);store.approve(artifact)
 file_candidate=next(c for c in candidates if c.provider_id=='qtinvoke_local')
 store.approve(capture_artifact(file_candidate,project_root=project))
 pair={'provider':'qtinvoke_demo','spec':'\ufeff  Ω\r\n${UNCHANGED}'}
 with patch.object(AuthorizedArtifact,'execute',execute):
  with resolver.invocation() as inv:
   first=valid(inv.resolve(pair))
   for _ in range(4):
    again=valid(inv.resolve(pair))
    assert again.resolution.to_dict()==first.resolution.to_dict()
    assert again.provenance['invocation']['cache_hit']
    assert again.provenance['worker']['pid']==first.provenance['worker']['pid']
    assert not again.provenance['execution_requested']
   assert len(counts)==1
   assert first.provenance['source']=='entry_point'
   assert first.resolution.description['helper']=='reviewed'
   cases.append('installed-provider-repeated-requests-one-worker')
   for provider,origin in [('qtinvoke_local','file'),('qtinvoke_builtin','bundled')]:
    for _ in range(2):
     report=valid(inv.resolve(dict(pair,provider=provider)))
     assert report.provenance['source']==origin
   assert len(counts)==3
   cases.append('file-and-bundled-separate-provider-keys')
   bad=dict(pair,spec='bad')
   for _ in range(2):assert inv.resolve(bad).resolution.status=='invalid'
   assert len(counts)==4
   cases.append('deterministic-spec-rejection-reused')
   report=valid(inv.resolve(pair));data=report.to_dict()
   data['model_resolution']['description']['helper']='corrupted'
   data['model_resolution']['provenance']['artifact']['files'].clear()
   assert valid(inv.resolve(pair)).resolution.description['helper']=='reviewed'
   assert valid(inv.resolve(pair)).provenance['artifact']['files']
   cases.append('detached-data-and-provenance')
   inv.clear_cache();assert inv.cache_info()['retained_bytes']==0
   assert inv.cache_info()['providers']==3
   valid(inv.resolve(pair));assert len(counts)==5
   cases.append('explicit-clear-retains-pins-and-reexecutes')
  assert inv.cache_info()['closed'] and inv.cache_info()['retained_bytes']==0
  with resolver.invocation(limits=InvocationLimits(max_entries=1)) as inv:
   initial=len(counts)
   for spec in ('a','b','a'):valid(inv.resolve(dict(pair,spec=spec)))
   assert len(counts)==initial+3
   assert inv.cache_info()['entries']==1 and inv.cache_info()['evictions']==2
   cases.append('bounded-lru-eviction')
  def cli(args):
   out=io.StringIO();err=io.StringIO()
   with contextlib.redirect_stdout(out),contextlib.redirect_stderr(err):
    code=main(['--root',str(project),*args,'--json'])
   assert code==0,err.getvalue()
   return json.loads(out.getvalue())
  cli(['init'])
  for ident in ('01.01','01.02'):
   cli(['add',ident,'--title','Shared request','--model-validation','skip','--model-provider',pair['provider'],'--model-spec',pair['spec']])
  before={p.name:p.read_bytes() for p in project.iterdir() if p.is_file()}
  tracker=Tracker(project)
  with resolver.invocation() as inv:
   initial=len(counts)
   valid(inv.resolve_task(tracker.tasks['01.01']));valid(inv.resolve_task(tracker.tasks['01.02']))
   assert len(counts)==initial+1
  assert before=={p.name:p.read_bytes() for p in project.iterdir() if p.is_file()}
  cases.append('distinct-tasks-share-raw-request-without-publication')
  with resolver.invocation() as inv:
   valid(inv.resolve(pair));initial=len(counts)
   helper=Path(artifact.identity['root'])/'qtinvoke_provider/helper.py';old=helper.read_bytes()
   try:
    helper.write_text('VALUE="changed"\n')
    result=inv.resolve(pair)
    assert result.resolution.reason=='provider_artifact_error' and result.resolution.description is None
    assert inv.cache_info()['invalidated'] and len(counts)==initial
    fresh=capture_artifact(candidate,project_root=project);store.approve(fresh)
    assert inv.resolve(pair).resolution.reason=='invocation_changed'
    with resolver.invocation() as new:
     assert valid(new.resolve(pair)).resolution.description['helper']=='changed'
   finally:helper.write_bytes(old)
   store.approve(artifact)
  cases.append('helper-change-reapproval-and-new-invocation-required')
  with resolver.invocation() as inv:
   valid(inv.resolve(pair));initial=len(counts)
   store.revoke(artifact)
   assert inv.resolve(pair).resolution.reason=='invocation_changed'
   assert len(counts)==initial
  store.approve(artifact)
  cases.append('revocation-blocks-cache-hit')
  def forbidden(*a,**kw):raise AssertionError('ordinary tracker invoked providers')
  for args in (['status','01.01'],['plan'],['check','--generated'],['edit','01.01','--title','Renamed']):
   with patch.object(ProviderResolver,'invocation',forbidden),patch.object(type(cfg),'discover',forbidden):cli(args)
  cases.append('ordinary-tracker-provider-free')
  report={'passed':True,'cases':cases,'origin':module.__file__,'interpreter':sys.executable,
          'all_origins':True,'ordinary_cli_provider_free':True,'worker_calls':len(counts),
          'first_provenance':first.provenance}
 print(json.dumps(report))
finally:bundle.unlink(missing_ok=True)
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
name="qtinvoke-provider"
version="1.0"
dependencies=["queuetie>=0.20.1"]
[project.entry-points."queuetie.providers"]
qtinvoke_demo="qtinvoke_provider:plugin"
[tool.setuptools.package-data]
qtinvoke_provider=["*.json"]
''')
    package=source/'qtinvoke_provider';package.mkdir()
    (package/'__init__.py').write_text('''from queuetie.provider_api import ModelSpecResult, InvalidModelSpecError
from .helper import VALUE
class P:
 api_version=1
 provider_id="qtinvoke_demo"
 plugin_version="1.0"
 description_schema="qtinvoke.v1"
 def parse_model_spec(self,raw_spec,*,config):
  if raw_spec=="bad":raise InvalidModelSpecError("invalid")
  return ModelSpecResult({"raw":raw_spec,"helper":VALUE,"profile":config.get("profile")})
plugin=P()
''')
    (package/'helper.py').write_text('VALUE="reviewed"\n')
    (package/'qtinvoke_demo.provider.json').write_text(json.dumps({'schema_version':1,'files':['qtinvoke_provider/helper.py']}))
    run([builder_python or sys.executable,'-c','from setuptools.build_meta import build_wheel;import sys;build_wheel(sys.argv[1])',wheels],cwd=source)
    wheel,=wheels.glob('*.whl');run([python,'-m','pip','install','--no-index','--no-deps',wheel])
    driver=root/'driver.py';driver.write_text(DRIVER)
    result=run([python,'-B',driver,root]);assert not result.stderr,result.stderr
    report=json.loads(result.stdout)
    assert report['passed'] and len(report['cases'])==10,report
    return dict(report,commands=commands)
