"""One actual source/wrapper/installed-wheel example qualification workflow."""
from pathlib import Path
import json
import os
import shutil
import subprocess
import sys
import tarfile

ROOT = Path(__file__).resolve().parents[1]
DRIVER = r'''
import contextlib, io, json, sys
from pathlib import Path
from unittest.mock import patch
from queuetie.provider_configuration import resolve_provider_configuration
from queuetie.provider_artifacts import capture_artifact
from queuetie.provider_conformance import check_provider, read_suite, main
from queuetie.provider_trust import UserTrustStore, ProviderTrustError
root=Path(sys.argv[1]);examples=root/'examples';project=root/'project';project.mkdir(mode=0o700)
plugins=project/'plugins';plugins.mkdir(mode=0o700)
(plugins/'demo_tokens.py').write_bytes((examples/'file/demo_tokens.py').read_bytes())
marker=root/'imported'
(plugins/'never_import.py').write_text('open('+repr(str(marker))+',"w").write("bad")\nraise RuntimeError("do not import")\n')
configuration=resolve_provider_configuration(project_root=project,project={
 'discovery':{'include_user':False,'include_entry_points':True,'directories':['plugins']}})
registry=configuration.registry(configuration.discover())
candidates={name:next(c for c in registry.candidates if c.provider_id==name) for name in ('demo_tokens','demo_json')}
assert candidates['demo_tokens'].source=='file' and candidates['demo_json'].source=='entry_point'
assert not marker.exists() and 'qt_demo_json' not in sys.modules
store=UserTrustStore(root/'user/trust',project)
cases=['metadata-only-real-discovery']
reports={}
for provider,corpus_path in [('demo_tokens',examples/'file/corpus.json'),('demo_json',examples/'entry-point/corpus.json')]:
 artifact=capture_artifact(candidates[provider],project_root=project)
 try:store.authorize(artifact)
 except ProviderTrustError:pass
 else:raise AssertionError('unapproved example executed')
 store.approve(artifact)
 reports[provider]=check_provider(store.authorize(artifact),read_suite(corpus_path)).to_dict()
 assert reports[provider]['passed'],reports[provider]
 assert reports[provider]['executed_attempts']==2*reports[provider]['expected_cases']
 assert all(len(c['runs'])==2 for c in reports[provider]['cases'])
 cases.append(provider+'-positive-negative-config-and-repeat-corpus')
assert reports['demo_tokens']['expected_cases']==14 and reports['demo_json']['expected_cases']==19
# The tools are independently invokable and reuse, but never create, approvals.
with contextlib.redirect_stdout(io.StringIO()) as output,contextlib.redirect_stderr(io.StringIO()) as errors:
 code=main(['check','--directory',str(plugins),'--project-root',str(project),
   '--candidate',candidates['demo_json'].candidate_id,'--suite',str(examples/'entry-point/corpus.json'),
   '--trust-store',str(store.directory)])
assert code==0,errors.getvalue()
assert json.loads(output.getvalue())['data']['passed']
cases.append('explicit-installed-provider-check')
# Mutating an expected version cannot pass even when syntax parses successfully.
from queuetie.provider_conformance import ConformanceSuite
suite=read_suite(examples/'file/corpus.json').to_dict();suite['identity']['plugin_version']='2.0.0'
a=capture_artifact(candidates['demo_tokens'],project_root=project)
r=check_provider(store.authorize(a),ConformanceSuite(suite)).to_dict()
assert r['complete'] and not r['passed']
cases.append('version-failure-is-not-accepted')
# Revoke the selected installed plugin, then check that listing remains safe.
a=capture_artifact(candidates['demo_json'],project_root=project);store.revoke(a)
with contextlib.redirect_stdout(io.StringIO()) as output:
 assert main(['list','--directory',str(plugins)])==0
assert not marker.exists() and 'qt_demo_json' not in sys.modules
cases.append('revoked-and-broken-candidates-remain-listable')
# Ordinary tracker commands do not import the author tooling.
from queuetie.cli import main as cli
with patch('queuetie.provider_conformance.check_provider',side_effect=AssertionError('unexpected provider check')):
 with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
  assert cli(['--root',str(project),'init','--json'])==0
  assert cli(['--root',str(project),'add','01.01','--title','raw','--model-provider','missing',
              '--model-spec','anything','--model-validation','skip','--json'])==0
  assert cli(['--root',str(project),'status','01.01','--json'])==0
cases.append('ordinary-cli-remains-provider-free')
# An explicit import positive control proves the listing marker is effective.
import runpy
try:runpy.run_path(str(plugins/'never_import.py'))
except RuntimeError:pass
else:raise AssertionError('positive control did not fail')
assert marker.read_text()=='bad'
cases.append('import-tripwire-positive-control')
import queuetie
print(json.dumps(dict(passed=True,cases=cases,reports=reports,origin=queuetie.__file__,interpreter=sys.executable)))
'''


def run_scenario(python, root, *, env=None, examples_root=None, builder_python=None):
    root=Path(root);root.mkdir(parents=True,exist_ok=False,mode=0o700)
    env=dict(os.environ if env is None else env)
    env.update(PIP_NO_INDEX='1',PIP_DISABLE_PIP_VERSION_CHECK='1',PYTHONDONTWRITEBYTECODE='1',PYTHONNOUSERSITE='1')
    commands=[]
    def run(argv,cwd=root):
        result=subprocess.run(list(map(str,argv)),cwd=cwd,env=env,text=True,encoding='utf-8',
                              capture_output=True,timeout=180)
        commands.append(dict(argv=list(map(str,argv)),exit_code=result.returncode,stdout=result.stdout,stderr=result.stderr))
        assert result.returncode==0,result.stdout+result.stderr
        return result
    examples=root/'examples';shutil.copytree(examples_root or ROOT/'docs/examples/providers',examples)
    source=examples/'entry-point';output=root/'dist';output.mkdir()
    run([builder_python or sys.executable,'-c',
         'from setuptools.build_meta import build_sdist;import sys;build_sdist(sys.argv[1])',output],cwd=source)
    sdist,=output.glob('*.tar.gz');unpacked=root/'sdist';unpacked.mkdir()
    with tarfile.open(sdist) as archive:
        names=archive.getnames()
        for relative in ('pyproject.toml','README.md','corpus.json','src/qt_demo_json/__init__.py',
                         'src/qt_demo_json/profiles.py','src/qt_demo_json/demo_json.provider.json'):
            member=next(m for m in archive.getmembers() if m.name.endswith('/'+relative))
            assert archive.extractfile(member).read()==(source/relative).read_bytes(),relative
        for member in archive.getmembers():
            path=Path(member.name)
            assert not path.is_absolute() and '..' not in path.parts and (member.isdir() or member.isfile())
        archive.extractall(unpacked,filter='data')
    delivered,=unpacked.iterdir()
    run([builder_python or sys.executable,'-c',
         'from setuptools.build_meta import build_wheel;import sys;build_wheel(sys.argv[1])',output],cwd=delivered)
    wheel,=output.glob('*.whl')
    run([python,'-m','pip','install','--no-index','--no-deps',wheel])
    driver=root/'driver.py';driver.write_text(DRIVER)
    result=run([python,'-B',driver,root]);assert not result.stderr,result.stderr
    report=json.loads(result.stdout)
    assert report['passed'] and len(report['cases'])==8,report
    return dict(report,commands=commands)
