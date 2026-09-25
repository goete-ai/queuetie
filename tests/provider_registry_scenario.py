"""Real bundled/file/installed candidates in source, wrapper and wheel interpreters.

All installation and fixture creation below is explicit disposable test setup,
never behavior of provider discovery/selection. Bundled fixtures are removed.
"""
from __future__ import annotations
import json
import os
from pathlib import Path
import subprocess
import sys

DRIVER = r'''
import contextlib, hashlib, importlib, importlib.metadata, importlib.util, io, json
import os, pathlib, socket, subprocess, sys
from unittest.mock import patch
from queuetie import provider_registry as registry, provider_discovery as discovery, provider_entry_points as ep
from queuetie.provider_registry import CandidateTrust, ProviderBinding, ProviderSelectionError
from queuetie.provider_worker import execute_provider
from queuetie.cli import main
root=pathlib.Path(sys.argv[1]); provider='qtrg_demo'; cases=[]; attempts=[]
bundle=discovery.bundled_provider_directory()/(provider+'.py')
external=root/'project-plugins'; external.mkdir(); file=external/(provider+'.py')
sentinel=root/'file-imported'
code='from pathlib import Path\nPath('+repr(str(sentinel))+').write_text("loaded")\nfrom queuetie.provider_api import ModelSpecResult\nclass P:\n api_version=1\n provider_id="qtrg_demo"\n plugin_version="1"\n description_schema="demo.v1"\n def parse_model_spec(self, raw_spec, *, config):\n  return ModelSpecResult({"raw":raw_spec})\nplugin=P()\n'
assert not bundle.exists()
def capture():
 return discovery.discover_providers(additional_roots=[external],entry_points=ep.capture_entry_points())
def error(reg,code):
 try:reg.select(provider)
 except ProviderSelectionError as exc:
  assert exc.code==code,(exc.code,code); assert exc.as_dict()['selected'] is None
 else:raise AssertionError('selection should fail: '+code)
def forbidden(*a,**k):attempts.append('blocked');raise AssertionError('side effect during selection')
try:
 bundle.write_text('raise RuntimeError("bundled fixture must not load")\n')
 file.write_text(code)
 snapshot=capture(); candidates=[c for c in snapshot.candidates if c.provider_id==provider]
 assert len(candidates)==3,[c.as_dict() for c in candidates]
 bundled=next(c for c in candidates if c.source=='bundled')
 local=next(c for c in candidates if c.source=='file')
 installed=next(c for c in candidates if c.source=='entry_point')
 grants=[CandidateTrust(provider,local.candidate_id,'pinned_artifact'),CandidateTrust(provider,installed.candidate_id,'installed_environment')]
 with patch('builtins.open',side_effect=forbidden),patch.object(pathlib.Path,'read_bytes',side_effect=forbidden),patch.object(os,'scandir',side_effect=forbidden),patch.object(importlib,'import_module',side_effect=forbidden),patch.object(importlib.util,'find_spec',side_effect=forbidden),patch.object(importlib.metadata.EntryPoint,'load',side_effect=forbidden),patch.object(socket,'socket',side_effect=forbidden),patch.object(subprocess,'Popen',side_effect=forbidden):
  assert registry.build_provider_registry(snapshot).select(provider).candidate.source=='bundled';cases.append('trusted-bundle-untrusted-lookalikes')
  error(registry.build_provider_registry(snapshot,trust_assertions=grants),'provider_ambiguous');cases.append('three-source-ambiguity')
  binding=ProviderBinding(provider,local.candidate_id,'project')
  error(registry.build_provider_registry(snapshot,bindings=[binding]),'binding_untrusted');cases.append('binding-not-trust')
  selected=registry.build_provider_registry(snapshot,bindings=[binding],trust_assertions=grants).select(provider)
  assert selected.candidate.source=='file' and selected.as_dict()['explicit_external_replacement'];cases.append('explicit-external-replacement')
  installed_selection=registry.build_provider_registry(snapshot,bindings=[ProviderBinding(provider,installed.candidate_id)],trust_assertions=grants).select(provider)
  assert installed_selection.candidate.source=='entry_point';cases.append('explicit-installed-replacement')
  error(registry.build_provider_registry(snapshot,trust_assertions=grants[:1],disabled_candidates=[bundled.candidate_id]),'external_binding_required');cases.append('disabled-bundle-no-silent-fallback')
 assert not attempts and not sentinel.exists()
 # Positive control: this guard does reject explicit provider loading.
 with patch.object(importlib.metadata.EntryPoint,'load',side_effect=forbidden):
  try:importlib.metadata.EntryPoint(name=provider,value='qtrg_installed:plugin',group='queuetie.providers').load()
  except AssertionError:pass
  else:raise AssertionError('guard not active')
 assert attempts==['blocked']
 pair={'provider':provider,'spec':'  Ω\r\n${LITERAL}'}
 result=execute_provider(selected.worker_target(source_sha256=hashlib.sha256(file.read_bytes()).hexdigest()),model_override=pair,config={},approved=True)
 assert result.resolution.status=='valid',result
 selected.check_loaded_identity(result.resolution.plugin)
 assert result.resolution.description=={'raw':pair['spec']}
 assert sentinel.read_text()=='loaded';cases.append('selected-worker-exact-raw')
 result=execute_provider(installed_selection.worker_target(),model_override=pair,config={},approved=True)
 assert result.resolution.reason=='provider_identity_mismatch',result
 assert not (root/'packaged-parser-ran').exists();cases.append('loaded-registration-mismatch-before-parse')
 file.unlink()
 error(registry.build_provider_registry(capture(),bindings=[binding]),'binding_stale');cases.append('stale-binding-no-fallback')
 # Ordinary raw authoring still neither discovers nor resolves providers.
 cli=[]
 for args in (['init','--json'],['add','01.01','--title','Opaque request','--model-provider',provider,'--model-spec','anything','--model-validation','skip','--json'],['status','01.01','--json']):
  output=io.StringIO()
  with patch.object(registry,'build_provider_registry',side_effect=forbidden),patch.object(discovery,'discover_providers',side_effect=forbidden),patch.object(ep,'capture_entry_points',side_effect=forbidden),contextlib.redirect_stdout(output):
   assert main(['--root',str(root/'tracker'),*args])==0
  assert json.loads(output.getvalue())['ok'];cli.append(args)
 assert attempts==['blocked'];cases.append('ordinary-commands-no-selection')
 assert not any(name.startswith('qtrg_') for name in sys.modules)
 print(json.dumps({'passed':True,'origin':registry.__file__,'interpreter':sys.executable,'cases':cases,'cli':cli,'guard_positive_control':True,'worker_identity_rejected':True,'provider_free_selection':True,'replacement':selected.as_dict()}))
finally:
 bundle.unlink(missing_ok=True)
'''


def run_scenario(python, root, *, env=None, builder_python=None):
    root=Path(root); root.mkdir(parents=True,exist_ok=False)
    env=dict(os.environ if env is None else env)
    env.update(PIP_NO_INDEX='1',PIP_DISABLE_PIP_VERSION_CHECK='1',PYTHONDONTWRITEBYTECODE='1',PYTHONNOUSERSITE='1')
    commands=[]
    def run(argv,cwd=root):
        result=subprocess.run(list(map(str,argv)),cwd=cwd,env=env,text=True,encoding='utf-8',capture_output=True,timeout=120)
        commands.append(dict(argv=list(map(str,argv)),exit_code=result.returncode,stdout=result.stdout,stderr=result.stderr))
        assert result.returncode==0,result.stdout+result.stderr
        return result
    source=root/'plugin source';source.mkdir(); wheels=root/'wheels';wheels.mkdir()
    (source/'pyproject.toml').write_text('''[build-system]
requires=["setuptools>=68"]
build-backend="setuptools.build_meta"
[project]
name="qtrg-installed"
version="1.0"
[project.entry-points."queuetie.providers"]
qtrg_demo="qtrg_installed:plugin"
[tool.setuptools]
py-modules=["qtrg_installed"]
''')
    (source/'qtrg_installed.py').write_text('from queuetie.provider_api import ModelSpecResult\nfrom pathlib import Path\nclass P:\n api_version=1\n provider_id="different"\n plugin_version="1"\n description_schema="demo.v1"\n def parse_model_spec(self, raw_spec, *, config):\n  Path('+repr(str(root/'packaged-parser-ran'))+').write_text("bad")\n  return ModelSpecResult({})\nplugin=P()\n')
    run([builder_python or sys.executable,'-c','from setuptools.build_meta import build_wheel; import sys; build_wheel(sys.argv[1])',wheels],cwd=source)
    wheel,=wheels.glob('*.whl')
    run([python,'-m','pip','install','--no-index','--no-deps',wheel])
    driver=root/'driver.py';driver.write_text(DRIVER)
    outcome=run([python,'-B',driver,root])
    assert not outcome.stderr,outcome.stderr
    report=json.loads(outcome.stdout)
    assert report['passed'] and len(report['cases'])==10 and report['guard_positive_control']
    return dict(report,commands=commands)
