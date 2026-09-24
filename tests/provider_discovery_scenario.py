"""Shared 15.01 acceptance for disposable source/wrapper/editable/wheel installs.

The caller MUST supply a disposable installed package directory. Fixtures briefly
occupy that directory, and are restored even on failure. No provider is loaded.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess

DRIVER = r'''
import contextlib,importlib.abc,importlib.metadata,io,json,os,sys
from pathlib import Path
from unittest.mock import patch
import queuetie
from queuetie import provider_discovery
from queuetie.cli import main

expected=Path(sys.argv[1]).resolve()
package=Path(provider_discovery.__file__).resolve().parent
assert package==expected,(package,expected)
root=package/'provider_plugins'
assert root.is_dir() and (root/'__init__.py').is_file(),root
work=Path.cwd()
project=work/'elsewhere project Ω';project.mkdir()
foreign=project/'src/queuetie/provider_plugins';foreign.mkdir(parents=True)
foreign_file=foreign/'qtdiscovery_a.py';foreign_file.write_text("raise AssertionError('project code')\n")
initializer=root/'__init__.py';saved_init=initializer.read_bytes();saved_stat=initializer.stat()
names=['qtdiscovery_a','qtdiscovery_b','qtdiscovery_c']
fixtures=[root/(name+'.py') for name in names]
assert all(not path.exists() for path in fixtures)
saved_root=package/'_qtdiscovery_saved_root'
assert not saved_root.exists()
rows=[]
blocked=[]
class Guard(importlib.abc.MetaPathFinder):
    def find_spec(self,fullname,path=None,target=None):
        if fullname=='queuetie.provider_plugins' or fullname.startswith('queuetie.provider_plugins.'):
            blocked.append(fullname)
            raise AssertionError('provider package import forbidden')
guard=Guard();sys.meta_path.insert(0,guard)

def snapshot(case,**kwargs):
    with patch.object(importlib.metadata,'entry_points',side_effect=AssertionError('no entry point scan')):
        report=provider_discovery.discover_providers(**kwargs)
    assert report.package_directory==str(package)
    assert report.roots[0].path==str(root) and report.roots[0].required
    assert report.roots[0].source=='bundled'
    assert not blocked,blocked
    assert 'queuetie.provider_plugins' not in sys.modules
    rows.append({'case':case,'report':report.as_dict()})
    return report

try:
    # An import-time print/exception, invalid syntax, and a missing dependency all
    # remain visible metadata. Even __init__.py must not be executed.
    initializer.write_bytes(saved_init+b"\nraise AssertionError('initializer ran')\n")
    for path,source in zip(fixtures,["print('unwanted'); raise AssertionError('plugin ran')",
                                    "this is not valid Python !", "import nonexistent_provider_dependency_1501"]):
        path.write_text(source,encoding='utf-8')
    os.environ.update(HOME=str(project/'home'),XDG_CONFIG_HOME=str(project/'xdg'),
                      QUEUETIE_PROVIDER_DIR=str(foreign),QUEUETIE_DISABLE_BUNDLED='1')
    sys.argv=['unrelated/launcher','--root',str(project),'providers','list']
    first=snapshot('no_project_config')
    ours=[c for c in first.candidates if c.provider_id in names]
    assert [c.provider_id for c in ours]==names
    assert all(c.trust=='bundled' and not c.disabled for c in ours)
    all_disabled=snapshot('all_disabled',disabled_providers=names)
    assert all(c.disabled for c in all_disabled.candidates if c.provider_id in names)
    assert [c.candidate_id for c in all_disabled.candidates]==[c.candidate_id for c in first.candidates]
    extras=snapshot('additional_and_lookalike_roots',additional_roots=[foreign,root,foreign])
    foreign_rows=[c for c in extras.candidates if c.source=='file']
    assert len(foreign_rows)==1 and foreign_rows[0].trust=='untrusted'
    assert len(extras.roots)==2 and len({c.candidate_id for c in extras.candidates})==len(extras.candidates)
    # Real existing CLI entry point with --root elsewhere remains plugin-free.
    for args in [['--root',str(project),'init','--json'],
                 ['--root',str(project),'status','--json'],
                 ['--root',str(project),'plan','--json']]:
        stream=io.StringIO()
        with patch.object(provider_discovery,'discover_providers',side_effect=AssertionError('ordinary command discovery')), \
             contextlib.redirect_stdout(stream):
            assert main(args)==0,args
        assert json.loads(stream.getvalue())['ok']
    os.chdir(project)
    current=snapshot('explicit_root_and_changed_cwd')
    assert current==first
    # Missing is not empty, and neither causes fallback to the project lookalike.
    root.rename(saved_root)
    missing=snapshot('missing_bundled_root',additional_roots=[foreign])
    assert not missing.complete and missing.roots[0].status=='missing'
    assert all(c.trust=='untrusted' for c in missing.candidates)
    root.mkdir()
    empty=snapshot('empty_bundled_root')
    assert empty.complete and empty.candidates==()
    root.rmdir();saved_root.rename(root)
    # Positive control: a forbidden import really is intercepted.
    import importlib
    try: importlib.import_module('queuetie.provider_plugins')
    except AssertionError: pass
    else: raise AssertionError('import guard failed its positive control')
    assert blocked==['queuetie.provider_plugins'],blocked
finally:
    os.chdir(work)
    sys.meta_path.remove(guard)
    if saved_root.exists():
        if root.exists(): root.rmdir()
        saved_root.rename(root)
    for path in fixtures:
        if path.exists():path.unlink()
    initializer.write_bytes(saved_init)
    os.utime(initializer,ns=(saved_stat.st_atime_ns,saved_stat.st_mtime_ns))
assert initializer.read_bytes()==saved_init
assert all(not p.exists() for p in fixtures)
print(json.dumps({'passed':True,'origin':provider_discovery.__file__,'package_directory':str(package),
                  'interpreter':sys.executable,'rows':rows,'import_guard_positive_control':True,
                  'ordinary_cli_provider_free':True,'fixtures_restored':True}))
'''


def run_scenario(python, root, *, package_directory, env=None):
    root = Path(root)
    root.mkdir(parents=True, exist_ok=False)
    driver = root / 'discovery_driver.py'
    driver.write_text(DRIVER, encoding='utf-8')
    environment = dict(os.environ if env is None else env)
    result = subprocess.run([str(python), '-B', str(driver), str(package_directory)],
                            cwd=root, env=environment, text=True, encoding='utf-8',
                            capture_output=True, timeout=60)
    assert result.returncode == 0, result.stdout + result.stderr
    assert not result.stderr, result.stderr
    report = json.loads(result.stdout)
    assert report['passed'] and report['fixtures_restored'] and report['import_guard_positive_control'], report
    assert len(report['rows']) == 6, report
    return report
