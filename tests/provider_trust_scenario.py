"""Actual user approval and captured execution under each installation mode."""
from __future__ import annotations
import json
import os
from pathlib import Path
import subprocess
import sys

DRIVER = r'''
import contextlib, importlib, io, json, pathlib, sys
from unittest.mock import patch
from queuetie import provider_trust as trust
from queuetie.provider_artifacts import capture_provider_artifact
from queuetie.provider_authorization import execute_authorized_provider
from queuetie.provider_discovery import discover_providers
from queuetie.provider_registry import build_provider_registry, ProviderBinding
from queuetie.cli import main
root=pathlib.Path(sys.argv[1]).resolve(); project=root/'project'; project.mkdir()
plugins=project/'providers'; plugins.mkdir(); file=plugins/'qttrust.py'; marker=root/'imported'
helper=plugins/'helper.py'; helper.write_text('VALUE="approved helper"\n')
code='from pathlib import Path\nimport helper\nPath('+repr(str(marker))+').write_text("imported")\nfrom queuetie.provider_api import ModelSpecResult\nclass P:\n api_version=1\n provider_id="qttrust"\n plugin_version="1"\n description_schema="trust.v1"\n def parse_model_spec(self, raw_spec, *, config):\n  return ModelSpecResult({"raw":raw_spec,"helper":helper.VALUE,"origin":__file__})\nplugin=P()\n'
file.write_text(code); store=trust.ProviderTrustStore(root/'user-state',project_root=project)
snapshot=discover_providers(additional_roots=[plugins]); candidate=next(c for c in build_provider_registry(snapshot).candidates if c.provider_id=='qttrust')
def capture(files=('helper.py',)):
 return capture_provider_artifact(candidate,declared_files=files,project_root=project)
cases=[]; a=capture()
assert not store.authorize(a).authorized and not pathlib.Path(store.directory).exists();cases.append('missing-approval-no-side-effects')
with patch.object(importlib,'import_module',side_effect=AssertionError('approval imported code')):
 store.approve(a,reviewed_fingerprint=a.fingerprint)
assert not marker.exists();cases.append('review-and-pin-without-import')
d=store.authorize(a); assert d.scope=='pinned_artifact'
selected=build_provider_registry(snapshot,trust_assertions=[d.candidate_trust()],bindings=[ProviderBinding('qttrust',candidate.candidate_id)]).select('qttrust')
pair={'provider':'qttrust','spec':'  Ω\r\n${unchanged}'}
def execute(artifact=a):
 return execute_authorized_provider(selected,artifact,trust_store=store,model_override=pair,config={})
result=execute(); assert result.worker.resolution.status=='valid',result
assert marker.read_text()=='imported'; desc=result.worker.resolution.description
assert desc['raw']==pair['spec'] and desc['helper']=='approved helper' and not pathlib.Path(desc['origin']).exists();cases.append('captured-helper-private-execution-cleanup')
helper.write_text('VALUE="changed"\n'); result=execute(); assert not result.authorization.authorized and result.worker.pid is None;cases.append('changed-helper-invalidates')
helper.write_text('VALUE="approved helper"\n')
(plugins/'more.py').write_text('VALUE=2')
expanded=capture(('helper.py','more.py'));assert not store.authorize(expanded).authorized;cases.append('dependency-expansion-needs-review')
store.revoke(a); result=execute(); assert result.authorization.reason=='approval_revoked' and result.worker.pid is None;cases.append('revoke-refreshes-stale-selection')
store.approve(a,reviewed_fingerprint=a.fingerprint);assert execute().worker.resolution.status=='valid';cases.append('explicit-reapproval')
(project/'queuetie.toml').write_text('[providers]\ntrust_all=true\n')
try: trust.ProviderTrustStore(project/'state',project_root=project)
except trust.ProviderTrustError as e: assert e.code=='trust_store_inside_project'
else: raise AssertionError('project-controlled state accepted')
cases.append('project-self-approval-refused')
# Ordinary CLI paths still cannot consult any trust state.
tracker=root/'tracker'
for args in (['init','--json'],['add','01.01','--title','Raw','--model-provider','not_installed','--model-spec','opaque','--json'],['status','01.01','--json']):
 output=io.StringIO()
 with patch.object(trust.ProviderTrustStore,'authorize',side_effect=AssertionError('ordinary command consulted trust')),contextlib.redirect_stdout(output):
  assert main(['--root',str(tracker),*args])==0
 assert json.loads(output.getvalue())['ok']
cases.append('ordinary-cli-provider-free')
# A deliberate directory grant is separate and survives code updates only there.
user=root/'user-providers';user.mkdir();(user/'qttrust.py').write_text(code);(user/'helper.py').write_text('VALUE="user"')
review=trust.review_user_directory(user,project_root=project);store.approve_directory(review,reviewed_fingerprint=review.fingerprint)
u=next(c for c in build_provider_registry(discover_providers(additional_roots=[user])).candidates if c.provider_id=='qttrust')
u=capture_provider_artifact(u,declared_files=('helper.py',)); assert store.authorize(u).scope=='user_directory'
store.revoke_directory(review);assert not store.authorize(u).authorized;cases.append('directory-authority-explicit-and-revocable')
# A real installed wheel's helper is part of the pinned executable artifact.
from queuetie.provider_entry_points import capture_entry_points
installed=discover_providers(entry_points=capture_entry_points())
c=next(c for c in build_provider_registry(installed).candidates if c.provider_id=='qttrust_package')
a=capture_provider_artifact(c,declared_files=('qttrust_dependency.py',))
store.approve(a,reviewed_fingerprint=a.fingerprint)
d=store.authorize(a)
selected=build_provider_registry(installed,trust_assertions=[d.candidate_trust()]).select('qttrust_package')
request={'provider':'qttrust_package','spec':'  exact package request  '}
result=execute_authorized_provider(selected,a,trust_store=store,model_override=request,config={})
assert result.worker.resolution.status=='valid',result
assert result.worker.resolution.description=={'raw':request['spec'],'helper':'packaged helper'}
cases.append('installed-wheel-dependency-pin')
helper=pathlib.Path(a.root)/'qttrust_dependency.py';original=helper.read_bytes()
try:
 helper.write_text('VALUE="UNAPPROVED"\n')
 result=execute_authorized_provider(selected,a,trust_store=store,model_override=request,config={})
 assert not result.authorization.authorized and result.worker.pid is None
 cases.append('installed-dependency-replacement-rejected')
finally:
 helper.write_bytes(original)
print(json.dumps({'passed':True,'cases':cases,'origin':trust.__file__,'interpreter':sys.executable,'provider_free_authoring':True,'exact_capture':True}))
'''


def run_scenario(python, root, *, env=None):
    root=Path(root); root.mkdir(parents=True,exist_ok=False)
    environment=dict(os.environ if env is None else env)
    environment.update(PIP_NO_INDEX='1',PIP_DISABLE_PIP_VERSION_CHECK='1',PYTHONDONTWRITEBYTECODE='1',PYTHONNOUSERSITE='1')
    # Explicit disposable test setup, never installation as a trust side effect.
    source=root/'plugin source';source.mkdir();wheels=root/'wheels';wheels.mkdir()
    (source/'pyproject.toml').write_text('[build-system]\nrequires=["setuptools>=68"]\nbuild-backend="setuptools.build_meta"\n[project]\nname="qttrust-installed"\nversion="1.0"\n[project.entry-points."queuetie.providers"]\nqttrust_package="qttrust_installed:plugin"\n[tool.setuptools]\npy-modules=["qttrust_installed","qttrust_dependency"]\n')
    (source/'qttrust_dependency.py').write_text('VALUE="packaged helper"\n')
    (source/'qttrust_installed.py').write_text('from queuetie.provider_api import ModelSpecResult\nimport qttrust_dependency\nclass P:\n api_version=1\n provider_id="qttrust_package"\n plugin_version="1"\n description_schema="package.v1"\n def parse_model_spec(self, raw_spec, *, config):\n  return ModelSpecResult({"raw":raw_spec,"helper":qttrust_dependency.VALUE})\nplugin=P()\n')
    commands=[]
    def setup(argv, cwd):
        result=subprocess.run(list(map(str,argv)),cwd=cwd,env=environment,text=True,capture_output=True,timeout=120)
        commands.append(dict(argv=list(map(str,argv)),exit_code=result.returncode,stdout=result.stdout,stderr=result.stderr))
        assert result.returncode==0,result.stdout+result.stderr
    setup([sys.executable,'-c','from setuptools.build_meta import build_wheel; import sys; build_wheel(sys.argv[1])',wheels],source)
    wheel,=wheels.glob('*.whl')
    setup([python,'-m','pip','install','--no-index','--no-deps',wheel],root)
    command=[str(python),'-B','-c',DRIVER,str(root)]
    result=subprocess.run(command,cwd=root,env=environment,text=True,encoding='utf-8',capture_output=True,timeout=90)
    assert result.returncode==0,result.stdout+result.stderr
    assert not result.stderr,result.stderr
    report=json.loads(result.stdout)
    assert report['passed'] and len(report['cases'])==12
    return dict(report,command=command,exit_code=result.returncode,setup_commands=commands)
