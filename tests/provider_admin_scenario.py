"""15.07 shared real public-CLI workflow with a built and installed plugin wheel."""
from pathlib import Path
import json
import os
import shutil
import subprocess
import sys
import tarfile

ROOT=Path(__file__).resolve().parents[1]
DRIVER=r'''
import hashlib,json,os,runpy,subprocess,sys
from pathlib import Path
import queuetie
from queuetie.provider_discovery import bundled_provider_directory
root=Path(sys.argv[1]);command=json.loads(sys.argv[2]);project=root/'project';project.mkdir(mode=0o700)
plugins=project/'plugins';plugins.mkdir(mode=0o700);trust=root/'user/trust';examples=root/'examples'
(plugins/'demo_tokens.py').write_bytes((examples/'file/demo_tokens.py').read_bytes())
marker=root/'not-imported';parsed=root/'not-parsed'
(plugins/'never_import.py').write_text('open('+repr(str(marker))+',"w").write("bad")\nraise RuntimeError("not allowed")\n')
(project/'queuetie.toml').write_text('schema = 1\n[providers.discovery]\ndirectories = ["plugins"]\ninclude_user = false\ninclude_entry_points = true\n')
records=[];cases=[]
def cli(*args,expected=0,admin=True):
 argv=[*command,'--root',str(project)]
 if admin:
  argv+=['providers','--trust-store',str(trust)]
  if args[0]!='revoke':argv+=['--no-user-config']
 argv+=list(map(str,args))+['--json']
 p=subprocess.run(argv,cwd=project,env=os.environ,text=True,encoding='utf-8',capture_output=True,timeout=120)
 records.append(dict(argv=argv,exit_code=p.returncode,stdout=p.stdout,stderr=p.stderr))
 assert p.returncode==expected,(argv,p.stdout,p.stderr)
 assert not (p.stderr if expected==0 else p.stdout),(argv,p.stdout,p.stderr)
 doc=json.loads(p.stdout if expected==0 else p.stderr)
 assert doc['schema_version']==1 and doc['ok']==(expected==0) and doc['exit_code']==expected
 if admin:assert doc['command']=='providers'
 return doc['data'] if expected==0 else doc['error']
def files():return {str(p.relative_to(project)):p.read_bytes() for p in project.rglob('*') if p.is_file()}
cli('init',admin=False)
cli('add','01.01','--title','raw request','--model-provider','missing_provider','--model-spec','opaque','--model-validation','skip',admin=False)
assert cli('status','01.01',admin=False)['model_override']==dict(provider='missing_provider',spec='opaque')
before=files();cases.append('ordinary-tracker-and-raw-override-independent')
bundled=bundled_provider_directory()/'demo_admin_bundled.py';assert not bundled.exists()
bundled.write_text('from queuetie.provider_api import ModelSpecResult\nclass Plugin:\n api_version=1\n provider_id="demo_admin_bundled"\n plugin_version="1.0"\n description_schema="admin.demo.v1"\n def parse_model_spec(self,raw_spec,*,config):\n  open('+repr(str(parsed))+',"w").write("parse")\n  return ModelSpecResult({})\nplugin=Plugin()\n')
try:
 listing=cli('list');assert listing['metadata_only'] and not listing['trust_verified']
 rows={row['candidate']['provider_id']:row for row in listing['candidates']}
 assert {rows[n]['candidate']['source'] for n in ('demo_tokens','demo_json','demo_admin_bundled')}=={'file','entry_point','bundled'}
 assert rows['demo_json']['trust_observation']['state']=='untrusted'
 assert not marker.exists() and not trust.exists()
 assert listing['interpreter']['executable']==sys.executable
 cases.append('all-three-origins-metadata-only-no-trust-writes')
 loaded=cli('show','demo_admin_bundled','--load')
 assert loaded['passed'] and loaded['inspection']['status']=='loaded' and not loaded['inspection']['parser_called']
 assert not parsed.exists();cases.append('bundled-import-only-without-model-or-parser')
 assert cli('show','demo_tokens','--load',expected=2)['details']['reason']=='provider_untrusted'
 assert cli('show','absent')['providers']['absent']['reason']=='provider_missing'
 cases.append('untrusted-and-missing-never-execute')
 approvals={}
 for name in ('demo_tokens','demo_json'):
  cid=rows[name]['candidate']['candidate_id']
  review=cli('show',name,'--candidate',cid,'--review')
  assert not review['code_executed'] and not review['approved']
  approvals[name]=cli('approve',name,'--candidate',cid,'--fingerprint',review['artifact']['fingerprint'])
  assert approvals[name]['scope']=='pinned_artifact'
  shown=cli('show',name,'--load');assert shown['passed'] and shown['inspection']['scope']=='import_and_interface'
  assert shown['conformance'] is None and shown['inspection']['parser_called'] is False
 cases.append('explicit-reviewed-approvals-file-and-real-entry-point')
 reports={}
 for name,relative,count in [('demo_tokens','file/corpus.json',14),('demo_json','entry-point/corpus.json',19)]:
  reports[name]=cli('check',name,'--suite',examples/relative)
  assert reports[name]['passed'] and reports[name]['conformance']['complete']
  assert reports[name]['conformance']['expected_cases']==count
  assert reports[name]['conformance']['executed_attempts']==2*count
 cases.append('both-grammars-positive-negative-config-repeat-conformance')
 metadata=cli('show','demo_tokens');assert metadata['selection_is_preview'] and not metadata['trust_verified']
 assert metadata['candidates'][0]['trust_observation']['verification']=='not_checked'
 key=approvals['demo_json']['result']['key'];receipt=cli('revoke','--approval',key)
 assert receipt['result']['changed']
 assert cli('check','demo_json',expected=2)['details']['reason']=='provider_untrusted'
 assert not cli('revoke','--approval',key)['result']['changed']
 cases.append('stored-key-revocation-and-idempotent-retry')
 assert not marker.exists() and 'qt_demo_json' not in sys.modules and not parsed.exists()
 cases.append('no-unrelated-imports-no-parser-during-inspection')
 assert files()==before;cases.append('all-provider-operations-preserve-tracker-bytes')
 # Positive control after read-only assertions proves the ignored plugin is active code.
 try:runpy.run_path(str(plugins/'never_import.py'))
 except RuntimeError:pass
 else:raise AssertionError('import tripwire did not fire')
 assert marker.read_text()=='bad';cases.append('import-tripwire-positive-control')
finally:
 bundled.unlink()
assert not bundled.exists()
print(json.dumps(dict(passed=True,cases=cases,all_origins=True,fixtures_restored=True,
 ordinary_cli_provider_free=True,origin=queuetie.__file__,interpreter=sys.executable,records=records,reports=reports)))
'''


def run_scenario(python,root,*,env=None,examples_root=None,builder_python=None,command=None):
    root=Path(root);root.mkdir(parents=True,exist_ok=False,mode=0o700)
    env=dict(os.environ if env is None else env)
    home=root/'home';home.mkdir(mode=0o700)
    env.update(HOME=str(home),XDG_CONFIG_HOME=str(home/'config'),XDG_STATE_HOME=str(home/'state'),
               PIP_NO_INDEX='1',PIP_DISABLE_PIP_VERSION_CHECK='1',PYTHONDONTWRITEBYTECODE='1',PYTHONNOUSERSITE='1')
    commands=[]
    def run(argv,cwd=root):
        r=subprocess.run(list(map(str,argv)),cwd=cwd,env=env,text=True,encoding='utf-8',capture_output=True,timeout=180)
        commands.append(dict(argv=list(map(str,argv)),exit_code=r.returncode,stdout=r.stdout,stderr=r.stderr))
        assert r.returncode==0,r.stdout+r.stderr
        return r
    examples=root/'examples';shutil.copytree(examples_root or ROOT/'docs/examples/providers',examples)
    source=examples/'entry-point';dist=root/'dist';dist.mkdir()
    run([builder_python or sys.executable,'-c',
         'from setuptools.build_meta import build_sdist;import sys;build_sdist(sys.argv[1])',dist],cwd=source)
    sdist,=dist.glob('*.tar.gz');unpacked=root/'unpacked';unpacked.mkdir()
    with tarfile.open(sdist) as archive:
        for relative in ('pyproject.toml','README.md','corpus.json','src/qt_demo_json/__init__.py',
                         'src/qt_demo_json/profiles.py','src/qt_demo_json/demo_json.provider.json'):
            member=next(m for m in archive.getmembers() if m.name.endswith('/'+relative))
            assert archive.extractfile(member).read()==(source/relative).read_bytes(),relative
        for member in archive.getmembers():
            p=Path(member.name)
            assert not p.is_absolute() and '..' not in p.parts and (member.isdir() or member.isfile())
        archive.extractall(unpacked,filter='data')
    delivered,=unpacked.iterdir()
    run([builder_python or sys.executable,'-c',
         'from setuptools.build_meta import build_wheel;import sys;build_wheel(sys.argv[1])',dist],cwd=delivered)
    wheel,=dist.glob('*.whl')
    run([python,'-m','pip','install','--no-index','--no-deps','--force-reinstall',wheel])
    driver=root/'driver.py';driver.write_text(DRIVER)
    result=run([python,'-B',driver,root,json.dumps(list(map(str,command or [python,'-B','-m','queuetie'])))])
    assert not result.stderr,result.stderr
    report=json.loads(result.stdout)
    assert report['passed'] and len(report['cases'])==10,report
    return dict(report,commands=commands)
