"""15.02 acceptance shared by copied source, wrapper, editable and installed wheel.

Only disposable external directories are populated. The installed package is not
modified, and no provider source is read or imported during metadata discovery.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess

DRIVER = r'''
import contextlib,importlib.abc,importlib.metadata,io,json,os,runpy,sys
from pathlib import Path
from unittest.mock import patch
from queuetie import provider_discovery as discovery
from queuetie.cli import main

package=Path(discovery.__file__).resolve().parent
assert package==Path(sys.argv[1]).resolve()
base=Path.cwd().resolve()
project=base/'project Ω';project.mkdir()
cwd=base/'unrelated cwd';cwd.mkdir()
home=base/'home'
fallback=home/'.config/queuetie/providers'
xdg=base/'配置 user settings'
user=xdg/'queuetie/providers'
local=project/'local/providers'
extra=base/'extra/providers'
for path in (fallback,user,local,extra):path.mkdir(parents=True)
marker=base/'provider-was-executed'
code=f'from pathlib import Path\nPath({str(marker)!r}).write_text("BAD")\n'
for path,name in [(fallback,'qtloc_fallback'),(user,'qtloc_user'),(local,'qtloc_project'),(extra,'qtloc_extra')]:
    (path/(name+'.py')).write_text(code,encoding='utf-8')
(user/'broken.py').write_text('invalid syntax !')
(user/'dependency.py').write_text('import not_an_installed_provider_dependency_1502')
(user/'__init__.py').write_text(code)
(user/'Upper.py').write_text(code)
(user/'nested').mkdir();(user/'nested/qtloc_nested.py').write_text(code)
(user/'linked.py').symlink_to(local/'qtloc_project.py')
os.mkfifo(user/'fifo.py')
(user/'directory.py').mkdir()
(user/'qtloc_user.py').chmod(0)
# Parent aliases are captured, while final root aliases are rejected.
alias=project/'alias';alias.symlink_to(project/'local',target_is_directory=True)
escape=project/'escape';escape.symlink_to(extra.parent,target_is_directory=True)
root_alias=project/'root-alias';root_alias.symlink_to(local,target_is_directory=True)
rows=[];attempts=[]
roots=(fallback,user,local,extra)
def guarded_path(path):
    return isinstance(path,(str,bytes,os.PathLike)) and any(
        Path(os.fsdecode(path)).is_relative_to(root) for root in roots)
def audit(event,args):
    if event=='open' and args and guarded_path(args[0]):
        flags=args[2] if len(args)>2 else 0
        if not isinstance(flags,int) or not flags & os.O_DIRECTORY:
            attempts.append(event);raise AssertionError('provider source read')
    if event=='exec' and args and guarded_path(getattr(args[0],'co_filename','')):
        attempts.append(event);raise AssertionError('provider code execution')
sys.addaudithook(audit)
class Guard(importlib.abc.MetaPathFinder):
    def find_spec(self,name,path=None,target=None):
        if name=='queuetie.provider_plugins' or name.startswith(('queuetie.provider_plugins.','qtloc_')):
            attempts.append('import');raise AssertionError('provider import')
sys.meta_path.insert(0,Guard())
def record(name,locations):
    with patch.object(importlib.metadata,'entry_points',side_effect=AssertionError('entry point discovery')):
        result=discovery.discover_providers(file_locations=locations,disabled_providers=['qtloc_user'])
    assert result.roots[0].path==str(package/'provider_plugins') and result.roots[0].required
    assert not attempts and not marker.exists(),attempts
    assert all(c.trust=='untrusted' for c in result.candidates if c.source=='file')
    rows.append({'case':name,'report':result.as_dict()})
    return result
locations=discovery.capture_file_locations(environ={'XDG_CONFIG_HOME':str(xdg),'HOME':str(home)},
    project_root=project,project_roots=['local/providers'],additional_roots=[extra])
first=record('xdg_project_and_explicit',locations)
assert {c.provider_id for c in first.candidates if c.source=='file'}=={
    'qtloc_user','qtloc_project','qtloc_extra','broken','dependency'}
assert next(c for c in first.candidates if c.provider_id=='qtloc_user').disabled
fallback_result=record('invalid_xdg_fallback',discovery.capture_file_locations(
    environ={'XDG_CONFIG_HOME':'relative','HOME':str(home)}))
assert [c.provider_id for c in fallback_result.candidates if c.source=='file']==['qtloc_fallback']
assert [i.code for i in fallback_result.location_issues]==['ignored_xdg_config_home']
dedup=record('deduplicated_parent_aliases',discovery.capture_file_locations(include_user=False,
    project_root=project,project_roots=['local/providers','alias/providers'],additional_roots=[local,local]))
assert len([c for c in dedup.candidates if c.source=='file'])==1
root=next(r for r in dedup.roots if r.path==str(local))
assert len(root.locations)==3
unsafe=record('rejected_escape_and_root_alias',discovery.capture_file_locations(include_user=False,
    project_root=project,project_roots=['escape/providers','root-alias'],additional_roots=[extra]))
assert {i.code for r in unsafe.roots for i in r.issues}=={'project_escape','symlink_root'}
assert [c.provider_id for c in unsafe.candidates if c.source=='file']==['qtloc_extra']
assert not unsafe.complete
missing=record('missing_directory_without_creation',discovery.capture_file_locations(
    environ={'XDG_CONFIG_HOME':str(base/'missing')},home=home))
assert not missing.complete and not (base/'missing').exists()
assert not [c for c in missing.candidates if c.source=='file']
os.environ.update(HOME=str(cwd),XDG_CONFIG_HOME=str(cwd))
os.chdir(cwd)
current=record('captured_inputs_survive_cwd_and_env_changes',locations)
assert current==first
cli=[]
for args in (['init','--json'],['status','--json'],['plan','--json']):
    stream=io.StringIO()
    with patch.object(discovery,'discover_providers',side_effect=AssertionError('ordinary discovery')), \
         patch.object(discovery,'capture_file_locations',side_effect=AssertionError('ordinary path capture')), \
         contextlib.redirect_stdout(stream):
        assert main(['--root',str(project),*args])==0,args
    assert json.loads(stream.getvalue())['ok'];cli.append(args)
assert not attempts and not marker.exists()
# Positive control: actually attempting a provider-file read hits the live guard.
try: (local/'qtloc_project.py').read_text()
except AssertionError: pass
else: raise AssertionError('file guard was not live')
assert attempts==['open']
print(json.dumps({'passed':True,'origin':discovery.__file__,'package_directory':str(package),
    'interpreter':sys.executable,'rows':rows,'ordinary_cli_provider_free':True,
    'positive_control':True,'provider_sentinel_absent':not marker.exists(),'cli':cli}))
'''


def run_scenario(python, root, *, package_directory, env=None):
    root = Path(root)
    root.mkdir(parents=True, exist_ok=False)
    driver = root / 'file_locations_driver.py'
    driver.write_text(DRIVER, encoding='utf-8')
    result = subprocess.run([str(python), '-B', str(driver), str(package_directory)],
                            cwd=root, env=dict(os.environ if env is None else env),
                            text=True, encoding='utf-8', capture_output=True, timeout=60)
    assert result.returncode == 0, result.stdout + result.stderr
    assert not result.stderr, result.stderr
    report = json.loads(result.stdout)
    assert report['passed'] and report['positive_control'] and report['provider_sentinel_absent']
    assert len(report['rows']) == 6 and report['ordinary_cli_provider_free']
    return report
