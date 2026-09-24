#!/usr/bin/env python3
"""Qualify unconditional bundled discovery across five real installation modes.

Test-only poisoned providers are packaged into disposable copies, never into the
input checkout. This records focused, offline evidence, not a platform release.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import traceback
import zipfile

from release_support import clean_environment, copy_sources, digest, manifest, run_process, save_json
from verify_model_metadata import extract_sdist
from verify_platform import preflight

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tests'))
from provider_installation_scenario import (CONTROLS, MISSING, PHASES, inject_fixtures,
                                           run_scenario, validate_report)

MODES = ('source', 'relocated', 'editable', 'wheel', 'wrapper')


def _plugin_source(root):
    root.mkdir()
    (root/'pyproject.toml').write_text('''[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"
[project]
name = "queuetie-discovery-1508-fixture"
version = "0.0.1"
dependencies = ["queuetie-1508-nonexistent-dependency==0"]
[project.entry-points."queuetie.providers"]
qt1508_chosen = "qt1508_entry:plugin"
qt1508_ep_only = "qt1508_entry:plugin"
[tool.setuptools.packages.find]
where = ["src"]
''')
    path=root/'src/qt1508_entry';path.mkdir(parents=True)
    (path/'__init__.py').write_text(f'import {MISSING}\nraise RuntimeError("entry point was imported")\n')
    (root/'README.md').write_text('Disposable metadata-only qualification plugin. Never load or distribute it.\n')
    return root


def qualify_mode(mode, base, *, root=ROOT, output):
    """Run the identical fixture with an actual source/install/launcher variant."""
    if mode not in MODES:raise ValueError('unknown installation mode')
    base, root, output = Path(base), Path(root).resolve(), Path(output)
    base.mkdir(parents=True,exist_ok=False);output.mkdir(parents=True,exist_ok=False)
    env=clean_environment(python=sys.executable)
    records=[]
    def command(label,argv,cwd=base):
        row=run_process(argv,cwd=cwd,env=env,log=output/(label+'.log'),timeout=180)
        records.append(dict(label=label,cwd=str(cwd),**row));save_json(output/'build-commands.json',records)
        if row['exit_code']!=0 or row['outcome']!='exited':raise ValueError('qualification command failed: '+label)
        return (output/(label+'.log')).read_text(encoding='utf-8').splitlines()
    source=base/'source'
    input_manifest=copy_sources(root,source)
    fixture_hashes=inject_fixtures(source)
    expected=manifest(source)
    old_source=None
    if mode=='relocated':
        old_source=source;source=base/'relocated source Ω';old_source.rename(source)
        if old_source.exists():raise ValueError('old source root survived relocation')
    distributions=base/'distributions';distributions.mkdir()
    venv=base/'isolated env'
    if mode=='wrapper':
        venv=source/'.venv'
        if venv.exists():raise ValueError('wrapper was not fresh')
        command('wrapper-bootstrap',[source/'queuetie','--version'])
        marker=venv/'.queuetie-bootstrap.json';stamp=(marker.read_bytes(),marker.stat().st_mtime_ns)
    else:
        command('create-env',[sys.executable,'-m','venv',venv])
    python=venv/'bin/python'
    artifact_info={}
    if mode in ('wheel','editable'):
        if mode=='wheel':
            command('application-sdist',[sys.executable,'-c',
                'from setuptools.build_meta import build_sdist;import sys;build_sdist(sys.argv[1])',distributions],source)
            sdist,=distributions.glob('*.tar.gz')
            delivered=extract_sdist(sdist,base/'extracted source distribution',expected)
            command('application-wheel',[sys.executable,'-c',
                'from setuptools.build_meta import build_wheel;import sys;build_wheel(sys.argv[1])',distributions],delivered)
            artifact_info['sdist']={'sha256':digest(sdist.read_bytes()),'all_maintained_inputs_verified':True}
        else:
            command('application-editable',[sys.executable,'-c',
                'from setuptools.build_meta import build_editable;import sys;build_editable(sys.argv[1])',distributions],source)
        wheel,=distributions.glob('*.whl')
        if mode=='wheel':
            with zipfile.ZipFile(wheel) as archive:
                for name,sha in fixture_hashes.items():
                    if digest(archive.read(name))!=sha:raise ValueError('wheel dropped or changed bundled fixture: '+name)
        artifact_info['wheel']={'sha256':digest(wheel.read_bytes()),'packaged_fixtures_verified':mode=='wheel'}
        command('install-application',[python,'-m','pip','install','--no-index','--no-deps',wheel])
    # A real wheel with an intentionally absent declared dependency; no installer
    # is asked to resolve or fetch that dependency.
    plugin=_plugin_source(base/'plugin source');plugin_dist=base/'plugin distributions';plugin_dist.mkdir()
    command('plugin-sdist',[sys.executable,'-c',
        'from setuptools.build_meta import build_sdist;import sys;build_sdist(sys.argv[1])',plugin_dist],plugin)
    # Plugin is not a queuetie checkout; verify every authored file explicitly.
    plugin_expected={str(p.relative_to(plugin)):dict(sha256=digest(p.read_bytes()),size=p.stat().st_size,
                    mode=p.stat().st_mode&0o777) for p in [plugin/'pyproject.toml',plugin/'README.md',plugin/'src/qt1508_entry/__init__.py']}
    plugin_sdist,=plugin_dist.glob('*.tar.gz')
    delivered_plugin=extract_sdist(plugin_sdist,base/'extracted plugin',plugin_expected)
    command('plugin-wheel',[sys.executable,'-c',
        'from setuptools.build_meta import build_wheel;import sys;build_wheel(sys.argv[1])',plugin_dist],delivered_plugin)
    plugin_wheel,=plugin_dist.glob('*.whl')
    command('install-plugin',[python,'-m','pip','install','--no-index','--no-deps',plugin_wheel])
    artifact_info['plugin']={'sdist_sha256':digest(plugin_sdist.read_bytes()),'wheel_sha256':digest(plugin_wheel.read_bytes()),
                             'declared_dependency':MISSING,'dependency_installed':False}
    settings=dict(env)
    if mode in ('source','relocated','wrapper'):settings['PYTHONPATH']=str(source/'src')
    probe=output/'origin.json'
    script='import json,sys,sysconfig,queuetie;from pathlib import Path;Path(sys.argv[1]).write_text(json.dumps(dict(module=queuetie.__file__,executable=sys.executable,prefix=sys.prefix,path=sys.path,purelib=sysconfig.get_path("purelib"))))'
    row=run_process([python,'-B','-c',script,probe],cwd=base,env=settings,log=output/'origin.log',timeout=30)
    records.append(dict(label='origin',**row));save_json(output/'build-commands.json',records)
    if row['exit_code']:raise ValueError('installed origin probe failed')
    origin=json.loads(probe.read_text());package=Path(origin['module']).resolve().parent
    target=(Path(origin['purelib'])/'queuetie') if mode=='wheel' else source/'src/queuetie'
    if package!=target.resolve():raise ValueError('wrong running package origin')
    if mode=='wheel' and any(str(source) in p or str(root) in p for p in origin['path']):
        raise ValueError('wheel interpreter still imports source')
    entry=Path(origin['purelib'])/'qt1508_entry'
    if not (entry/'__init__.py').is_file():raise ValueError('fixture wheel not installed into active interpreter')
    startup=source/'src' if mode in ('source','relocated','wrapper') else base/'audit startup'
    if mode in ('editable','wheel'):
        # A distro may ship sitecustomize in the stdlib before site-packages.
        # Prepend ONLY the test hook directory, never application source. The
        # actual-PID receipt independently checks the installed package origin.
        startup.mkdir()
        settings['PYTHONPATH']=str(startup)
    launch=[source/'queuetie'] if mode=='wrapper' else ([venv/'bin/queuetie'] if mode in ('wheel','editable') else [python,'-B','-m','queuetie'])
    before_package={str(p.relative_to(package)):digest(p.read_bytes()) for p in package.rglob('*') if p.is_file() and '__pycache__' not in p.parts}
    value=run_scenario(python,base/'scenario',command=launch,env=settings,package_directory=package,
        startup_directory=startup,entry_directory=entry,fixture_hashes=fixture_hashes,report_path=output/'scenario.json')
    after_package={str(p.relative_to(package)):digest(p.read_bytes()) for p in package.rglob('*') if p.is_file() and '__pycache__' not in p.parts}
    wrapper_reused=None
    if mode=='wrapper':
        command('wrapper-reuse',[source/'queuetie','--version'])
        wrapper_reused=stamp==(marker.read_bytes(),marker.stat().st_mtime_ns)
    preserved=(manifest(source)==expected and manifest(root)==input_manifest and before_package==after_package)
    passed=validate_report(value) and preserved and (mode!='wrapper' or wrapper_reused)
    report=dict(schema_version=1,mode=mode,passed=passed,source_inputs_unchanged=preserved,fixture_hashes=fixture_hashes,
                application_inputs_verified=True,old_source_absent=old_source is None or not old_source.exists(),
                origin=origin,artifacts=artifact_info,wrapper_reused=wrapper_reused,
                phases=value['phases'],controls=value['controls'],command_count=len(value['commands']),
                scenario_sha256=digest((output/'scenario.json').read_bytes()),build_commands=records)
    save_json(output/'result.json',report)
    if not passed:raise ValueError('installation qualification failed: '+mode)
    return report


def verify(output, *, mode='all', root=ROOT):
    root, output=Path(root).resolve(),Path(output).resolve()
    if mode not in (*MODES,'all'):raise ValueError('unknown installation mode')
    if output==root or root in output.parents and output.relative_to(root).parts[0] not in {'build','verification'}:
        raise ValueError('output must be outside source or under build/verification')
    output.mkdir(parents=True,exist_ok=False)
    modes=MODES if mode=='all' else (mode,)
    report=dict(schema_version=1,task='15.08',passed=False,status='running',modes=list(modes),runs={},
                uid=os.geteuid(),started_at=datetime.now(timezone.utc).isoformat())
    before=manifest(root);save_json(output/'inputs.json',before)
    save_json(output/'result.json',report)
    try:
        identity,problems=preflight(bash='/bin/bash');report.update(environment=identity,setup_errors=problems)
        if problems:
            report['status']='setup_error';return report
        with tempfile.TemporaryDirectory(prefix='queuetie discovery qualification ') as name:
            base=Path(name)
            for item in modes:
                report['runs'][item]=qualify_mode(item,base/item,root=root,output=output/item)
                save_json(output/'result.json',report)
        report['passed']=set(report['runs'])==set(modes) and all(r['passed'] for r in report['runs'].values())
        report['status']='passed' if report['passed'] else 'failed'
    except KeyboardInterrupt:
        report.update(status='interrupted',passed=False)
    except Exception as error:
        report.update(status='failed',passed=False,message=str(error),traceback=traceback.format_exc())
    finally:
        report['source_inputs_unchanged']=manifest(root)==before
        if not report['source_inputs_unchanged']:report.update(status='failed',passed=False)
        report['finished_at']=datetime.now(timezone.utc).isoformat();save_json(output/'result.json',report)
    return report


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument('--output',required=True,type=Path)
    parser.add_argument('--mode',choices=(*MODES,'all'),default='all')
    args=parser.parse_args(argv)
    try:report=verify(args.output,mode=args.mode)
    except (ValueError,OSError) as error:parser.error(str(error))
    print(json.dumps({'passed':report['passed'],'status':report['status'],'report':str(args.output/'result.json')}))
    return 0 if report['passed'] else 1


if __name__=='__main__':raise SystemExit(main())
