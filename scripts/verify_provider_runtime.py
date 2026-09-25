#!/usr/bin/env python3
"""Qualify the hostile runtime matrix and provider-free CLI in real installations.

Offline developer tooling only. Temporary plugins deliberately crash or hang;
workers must contain them. This is not a live-model, benchmark or sandbox test.
"""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys
import tempfile
import traceback

from release_support import clean_environment, copy_sources, digest, manifest, run_process, save_json
from verify_model_metadata import extract_sdist
from verify_platform import preflight

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tests'))
from provider_runtime_corpus import FAULTS, corpus_fingerprint
from provider_runtime_scenario import run_scenario, validate_scenario, ORDINARY, PROBES, CONTROLS

MODES = ('source','wrapper','wheel')


def qualify_mode(mode, base, *, root=ROOT, output):
    if mode not in MODES:
        raise ValueError('unknown runtime qualification mode')
    root,base,output = Path(root).resolve(),Path(base),Path(output)
    base.mkdir(parents=True,exist_ok=False); output.mkdir(parents=True,exist_ok=False)
    env = clean_environment(python=sys.executable)
    records = []
    def run(label, argv, cwd=base):
        result = run_process(argv,cwd=cwd,env=env,log=output/(label+'.log'),timeout=180)
        records.append(dict(label=label,cwd=str(cwd),**result)); save_json(output/'commands.json',records)
        if result['exit_code'] or result['outcome']!='exited':
            raise ValueError('runtime qualification setup failed: '+label)
    source = base/'source'; expected = copy_sources(root,source)
    venv = source/'.venv' if mode=='wrapper' else base/'environment'
    stamp = None
    if mode=='wrapper':
        run('wrapper-bootstrap',[source/'queuetie','--version'])
        marker = venv/'.queuetie-bootstrap.json'; stamp = marker.read_bytes(),marker.stat().st_mtime_ns
    else:
        run('create-environment',[sys.executable,'-m','venv',venv])
    python = venv/'bin/python'
    artifacts = {}
    if mode=='wheel':
        dist = base/'distributions'; dist.mkdir()
        run('application-sdist',[sys.executable,'-c',
            'from setuptools.build_meta import build_sdist;import sys;build_sdist(sys.argv[1])',dist],source)
        sdist, = dist.glob('*.tar.gz')
        extracted = extract_sdist(sdist,base/'extracted-sdist',expected)
        run('application-wheel',[sys.executable,'-c',
            'from setuptools.build_meta import build_wheel;import sys;build_wheel(sys.argv[1])',dist],extracted)
        wheel, = dist.glob('*.whl')
        artifacts = {'sdist':digest(sdist.read_bytes()),'wheel':digest(wheel.read_bytes()),'all_sdist_inputs_verified':True}
        run('install-application',[python,'-m','pip','install','--no-index','--no-deps',wheel])
    settings = dict(env)
    if mode!='wheel':
        settings['PYTHONPATH'] = str(source/'src')
    probe = output/'origin.json'
    code = 'import json,sys,sysconfig,queuetie;from pathlib import Path;Path(sys.argv[1]).write_text(json.dumps(dict(module=queuetie.__file__,executable=sys.executable,prefix=sys.prefix,path=sys.path,purelib=sysconfig.get_path("purelib"))))'
    row = run_process([python,'-B','-c',code,probe],cwd=base,env=settings,log=output/'origin.log',timeout=30)
    records.append(dict(label='origin',**row)); save_json(output/'commands.json',records)
    if row['exit_code']:
        raise ValueError('runtime origin probe failed')
    origin = json.loads(probe.read_text()); package = Path(origin['module']).resolve().parent
    expected_package = Path(origin['purelib'])/'queuetie' if mode=='wheel' else source/'src/queuetie'
    if package!=expected_package.resolve() or mode=='wheel' and any(str(root) in p or str(source) in p for p in origin['path']):
        raise ValueError('wrong runtime installation')
    launch = [source/'queuetie'] if mode=='wrapper' else [python,'-B','-m','queuetie']
    before_package = {str(p.relative_to(package)):digest(p.read_bytes()) for p in package.rglob('*') if p.is_file() and '__pycache__' not in p.parts}
    value = run_scenario(python,base/'scenario',cli=list(map(str,launch)),env=settings,package=package,
                         report_path=output/'scenario.json',startup_directory=source/'src' if mode=='wrapper' else None)
    reused = None
    if mode=='wrapper':
        run('wrapper-reuse',[source/'queuetie','--version'])
        reused = stamp==(marker.read_bytes(),marker.stat().st_mtime_ns)
    after_package = {str(p.relative_to(package)):digest(p.read_bytes()) for p in package.rglob('*') if p.is_file() and '__pycache__' not in p.parts}
    preserved = expected==manifest(root)==manifest(source) and before_package==after_package
    report = dict(schema_version=1,mode=mode,passed=validate_scenario(value) and preserved and reused is not False,
        source_inputs_unchanged=preserved,origin=origin,artifacts=artifacts,wrapper_reused=reused,
        faults=list(FAULTS),ordinary=list(ORDINARY),probes=list(PROBES),controls=list(CONTROLS),
        process_tree_cases=6,corpus=corpus_fingerprint(),scenario_sha256=digest((output/'scenario.json').read_bytes()),build_commands=records)
    save_json(output/'result.json',report)
    if not report['passed']:
        raise ValueError('runtime installation qualification failed: '+mode)
    return report


def verify(output, *, mode='all', root=ROOT):
    root,output = Path(root).resolve(),Path(output).resolve()
    if mode not in (*MODES,'all'):
        raise ValueError('unknown runtime qualification mode')
    if output==root or root in output.parents and output.relative_to(root).parts[0] not in {'build','verification'}:
        raise ValueError('output must be outside source or under build/verification')
    output.mkdir(parents=True,exist_ok=False)
    modes = MODES if mode=='all' else (mode,)
    before = manifest(root); save_json(output/'inputs.json',before)
    report = dict(schema_version=1,task='14.08',passed=False,status='running',modes=list(modes),runs={},
                  uid=os.geteuid(),started_at=datetime.now(timezone.utc).isoformat())
    save_json(output/'result.json',report)
    try:
        identity,problems = preflight(bash='/bin/bash'); report.update(environment=identity,setup_errors=problems)
        if problems:
            report['status'] = 'setup_error'
            return report
        with tempfile.TemporaryDirectory(prefix='queuetie runtime qualification ') as temp:
            for item in modes:
                report['runs'][item] = qualify_mode(item,Path(temp)/item,root=root,output=output/item)
                save_json(output/'result.json',report)
        report['passed'] = set(report['runs'])==set(modes) and all(r['passed'] for r in report['runs'].values())
        report['status'] = 'passed' if report['passed'] else 'failed'
    except KeyboardInterrupt:
        report.update(status='interrupted',passed=False)
    except Exception as error:
        report.update(status='failed',passed=False,message=str(error),traceback=traceback.format_exc())
    finally:
        report['source_inputs_unchanged'] = before==manifest(root)
        if not report['source_inputs_unchanged']:
            report.update(status='failed',passed=False)
        report['finished_at'] = datetime.now(timezone.utc).isoformat(); save_json(output/'result.json',report)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument('--output',required=True,type=Path)
    parser.add_argument('--mode',choices=(*MODES,'all'),default='all')
    args = parser.parse_args(argv)
    try:
        report = verify(args.output,mode=args.mode)
    except (OSError,ValueError) as error:
        parser.error(str(error))
    print(json.dumps({'passed':report['passed'],'status':report['status'],'report':str(args.output/'result.json')}))
    return 0 if report['passed'] else 1


if __name__=='__main__':
    raise SystemExit(main())
