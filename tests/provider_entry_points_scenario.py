"""Build and install two real plugin wheels into a disposable interpreter.

The same scenario is used for copied source, fresh wrapper and installed queuetie.
No installation occurs in discovery; all pip/build calls below are test setup.
"""
from __future__ import annotations
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from path_fixtures import located

DRIVER = r'''
import contextlib, importlib, importlib.metadata, importlib.util, io, json
import os, pathlib, socket, subprocess, sys
from unittest.mock import patch
from queuetie import provider_entry_points as ep, provider_discovery as discovery
from queuetie.cli import main
mode=sys.argv[1]; base=pathlib.Path(sys.argv[2]); attempts=[]
def forbidden(*args,**kwargs):
    attempts.append('execution');raise AssertionError('provider execution during discovery')
with patch.object(importlib.metadata.EntryPoint,'load',side_effect=forbidden), \
     patch.object(importlib,'import_module',side_effect=forbidden), \
     patch.object(importlib.util,'find_spec',side_effect=forbidden), \
     patch.object(socket,'socket',side_effect=forbidden), \
     patch.object(subprocess,'Popen',side_effect=forbidden):
    snapshot=ep.capture_entry_points()
    combined=discovery.discover_providers(entry_points=snapshot,disabled_providers=['qteptest_demo'])
assert not attempts
assert combined.roots[0].required and combined.roots[0].source=='bundled'
assert combined.as_dict()['installed_environment']==snapshot.environment.as_dict()
assert not any(n.startswith('qteptest_') for n in sys.modules)
assert not list(base.glob('**/imported.sentinel'))
report=snapshot.inspect_provider('qteptest_demo')
if mode=='absent':
    assert report['status']=='absent',report
    assert report['reason']=='provider_not_installed_in_active_interpreter'
else:
    assert report['status']=='present' and len(report['candidates'])==2,report
    assert len({c['candidate_id'] for c in report['candidates']})==2
    assert all(c['trust']=='untrusted' for c in report['candidates'])
    assert all(c.disabled for c in combined.candidates if c.provider_id=='qteptest_demo')
    assert any('qteptest-never-installed' in r for c in snapshot.candidates for r in c.distribution.requires_dist)
    assert all(not c['distribution']['source_verified'] for c in report['candidates'])
    if mode=='malformed':
        assert not snapshot.complete
        assert any(i.code=='invalid_object_target' for i in snapshot.issues)
        assert snapshot.inspect_provider('missing')['status']=='incomplete'
    else:
        assert snapshot.complete,snapshot.issues
# Normal authoring does not capture provider metadata, much less import a plugin.
cli=[]
for args in (['init','--json'],['add','01.01','--title','Opaque model',
             '--model-provider','qteptest_demo','--model-spec','unknown;effort=high','--model-validation','skip','--json'],
             ['status','01.01','--json'],['plan','--json']):
    stream=io.StringIO()
    with patch.object(ep,'capture_entry_points',side_effect=forbidden), \
         patch.object(discovery,'discover_providers',side_effect=forbidden), \
         contextlib.redirect_stdout(stream):
        assert main(['--root',str(base/'project'),*args])==0,args
    assert json.loads(stream.getvalue())['ok'];cli.append(args)
assert not attempts
# Positive control verifies the guard used above actually rejects execution.
with patch.object(importlib.metadata.EntryPoint,'load',side_effect=forbidden):
    try: importlib.metadata.EntryPoint(name='qteptest_demo',value='qteptest_one:plugin',group='queuetie.providers').load()
    except AssertionError: pass
    else: raise AssertionError('load guard not active')
assert attempts==['execution']
print(json.dumps({'passed':True,'mode':mode,'origin':ep.__file__,'interpreter':sys.executable,
                  'presence':report,'discovery':snapshot.as_dict(),'positive_control':True,
                  'ordinary_cli_provider_free':True,'cli':cli}))
'''


def run_scenario(python, root, *, env=None, builder_python=None):
    root=Path(root);root.mkdir(parents=True,exist_ok=False)
    builder_python=builder_python or sys.executable
    env=dict(os.environ if env is None else env)
    env.update(PIP_NO_INDEX='1',PIP_DISABLE_PIP_VERSION_CHECK='1',PYTHONDONTWRITEBYTECODE='1',PYTHONNOUSERSITE='1')
    commands=[]
    def run(argv, *, cwd=root, environment=None, expected=0):
        result=subprocess.run([str(a) for a in argv],cwd=cwd,env=env if environment is None else environment,
                              text=True,encoding='utf-8',capture_output=True,timeout=120)
        commands.append(dict(argv=[str(a) for a in argv],exit_code=result.returncode,stdout=result.stdout,stderr=result.stderr))
        assert result.returncode==expected,result.stdout+result.stderr
        return result
    driver=root/'driver.py';driver.write_text(DRIVER,encoding='utf-8')
    rows=[]
    def observe(mode, target=python, environment=None, label=None):
        workspace=root/(label or mode);workspace.mkdir()
        result=run([target,'-B',driver,mode,workspace],environment=environment)
        assert not result.stderr,result.stderr
        report=json.loads(result.stdout)
        assert report['passed'] and report['positive_control'] and report['ordinary_cli_provider_free']
        rows.append(report);return report
    observe('absent')
    wheels=root/'wheels';wheels.mkdir()
    for token in ('one','two'):
        source=root/('plugin '+token);source.mkdir()
        (source/'pyproject.toml').write_text(f'''[build-system]
requires=["setuptools>=68"]
build-backend="setuptools.build_meta"
[project]
name="qteptest-{token}"
version="1.0"
dependencies=["qteptest-never-installed>=99"]
[project.entry-points."queuetie.providers"]
qteptest_demo="qteptest_{token}:plugin"
[tool.setuptools]
py-modules=["qteptest_{token}"]
''',encoding='utf-8')
        (source/f'qteptest_{token}.py').write_text('from pathlib import Path\nPath(__file__).with_name("imported.sentinel").write_text("loaded")\nraise RuntimeError("explicit import positive control")\n',encoding='utf-8')
        run([builder_python,'-c','from setuptools.build_meta import build_wheel; import sys; build_wheel(sys.argv[1])',wheels],cwd=source)
    archives=sorted(wheels.glob('*.whl'));assert len(archives)==2
    run([python,'-m','pip','install','--no-index','--no-deps',*archives])
    present=observe('present')
    assert present['interpreter']==located(python)  # canonical directory, final venv link kept
    # Same code, different interpreter/site-packages. Copy only the queuetie
    # package, not its enclosing site-packages or provider distribution metadata.
    wrong=root/'wrong-env'
    run([builder_python,'-m','venv','--without-pip',wrong])
    package=Path(present['origin']).parent
    copy=root/'wrong-source';copy.mkdir()
    shutil.copytree(package,copy/'queuetie',ignore=shutil.ignore_patterns('__pycache__'))
    wrong_env=dict(env,PYTHONPATH=str(copy))
    wrong_report=observe('absent',wrong/'bin/python',wrong_env,'wrong-interpreter')
    assert wrong_report['presence']['environment']['prefix']!=present['presence']['environment']['prefix']
    site=Path(present['presence']['candidates'][0]['distribution']['import_root'])
    broken=site/'qteptest_broken-1.dist-info';broken.mkdir()
    (broken/'METADATA').write_text('Metadata-Version: 2.3\nName: qteptest-broken\nVersion: 1\n')
    (broken/'entry_points.txt').write_text('[queuetie.providers]\nqteptest_bad = module:factory()\n')
    try:observe('malformed')
    finally:shutil.rmtree(broken)
    assert not (site/'imported.sentinel').exists()
    # Actual installed provider code has a visible side effect if loaded. It was
    # not loaded in any discovery above; explicit import demonstrates this.
    control=run([python,'-B','-c','import qteptest_one'],expected=1)
    assert 'explicit import positive control' in control.stderr
    assert (site/'imported.sentinel').read_text()=='loaded'
    (site/'imported.sentinel').unlink()
    return dict(passed=True,rows=rows,commands=commands,interpreter=str(python),
                origin=present['origin'],wrong_interpreter_reported=True,
                installed_import_positive_control=True,ordinary_cli_provider_free=True)
