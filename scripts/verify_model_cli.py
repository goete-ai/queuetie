#!/usr/bin/env python3
"""Qualify one offline model CLI lifecycle in source, wrapper and sdist-built wheel.

This focused task-16.08 runner is not a complete-suite or multi-platform release
claim. It retains real command receipts and failures, never overwrites evidence,
and uses local synthetic providers rather than first-party model semantics.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time
import traceback

from release_support import copy_sources, digest, manifest, save_json
from verify_model_metadata import extract_sdist
from verify_platform import preflight

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tests'))
from model_cli_workflow_scenario import PHASES, CHECKS, BARRIERS, CONTROLS, run_scenario, scenario_passed
from model_cli_workflow_support import offline_environment, snapshot

MODES = ('source', 'wrapper', 'wheel')

SETUP_GUARD = r'''
import json, os, sys
if 'QT_SETUP_AUDIT' in os.environ:
    _policy=json.loads(os.environ['QT_SETUP_AUDIT'])
    def _write(suffix, data):
        with open(os.path.join(_policy['folder'],_policy['token']+suffix),'a',encoding='utf-8') as f:
            f.write(json.dumps(data)+'\n')
    def _audit(event,args):
        # pip's vendored urllib3 probes local IPv6 support during import. Deny
        # even that bind before I/O, but distinguish the loopback/ephemeral
        # capability check from DNS, connections and arbitrary bindings.
        if event=='socket.bind' and isinstance(args[1],tuple) and args[1][:2] in (('::1',0),('127.0.0.1',0)):
            _write('-attempts.jsonl',dict(pid=os.getpid(),token=_policy['token'],
                kind='local_capability_denied',event=event,address=list(args[1])))
            raise OSError('offline qualification disables loopback capability binding')
        if event in ('socket.connect','socket.getaddrinfo','socket.gethostbyname',
                     'socket.gethostbyaddr','socket.sendto','socket.bind'):
            _write('-attempts.jsonl',dict(pid=os.getpid(),token=_policy['token'],kind='network',event=event))
            raise RuntimeError('offline build qualification forbids network')
    sys.addaudithook(_audit)
    _write('-'+str(os.getpid())+'.json',dict(pid=os.getpid(),token=_policy['token'],active=True))
'''


def platform_rows(root, environment, *, local_passed=False):
    """Report actual local execution separately from unexecuted CI runner labels."""
    rows = json.loads((Path(root)/'ci/platforms.json').read_text())['include']
    current_python = '.'.join(environment.get('python', '').split('.')[:2])
    result = []
    for row in rows:
        matching = (row['system']==environment.get('system') and
                    row['machine']==environment.get('machine') and row['python']==current_python)
        result.append(dict(row, ci_status='not_run', matches_local_runtime=matching,
            local_result=('passed' if local_passed else 'not_qualified') if matching else 'unavailable',
            limitation=('Matching Python/system/architecture ran locally; this is not execution on the named CI runner.'
                        if matching else 'This Python/system/architecture combination was not available in this run.')))
    return result


def setup_command(label, argv, *, cwd, env, audit, output, records, expected=0, guarded=True, control=False):
    """Record the actual process, bounded process group, and its setup audit receipt."""
    import uuid
    token = uuid.uuid4().hex
    policy = dict(folder=str(audit), token=token)
    settings = dict(env, QT_SETUP_AUDIT=json.dumps(policy))
    if guarded:
        settings['PYTHONPATH'] = str(audit)
    argv = list(map(str, argv))
    started = time.monotonic()
    with subprocess.Popen(argv, cwd=cwd, env=settings, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          start_new_session=True) as process:
        try:
            out, err = process.communicate(timeout=180)
        except BaseException:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            process.communicate(timeout=10)
            raise
        receipt = audit/(token+'-'+str(process.pid)+'.json')
        attempts = audit/(token+'-attempts.jsonl')
        row = dict(label=label, argv=argv, cwd=str(cwd), pid=process.pid, exit_code=process.returncode,
            expected=expected, seconds=time.monotonic()-started, stdout=out.decode('utf-8', errors='replace'),
            stderr=err.decode('utf-8', errors='replace'), guarded=guarded, control=control,
            guard=json.loads(receipt.read_text()) if receipt.exists() else None,
            attempts=[json.loads(s) for s in attempts.read_text().splitlines()] if attempts.exists() else [])
    records.append(row)
    save_json(output/'setup-commands.json', records)
    if process.returncode != expected:
        raise ValueError('setup command failed: '+label)
    if guarded:
        g = row['guard']
        if not g or g['active'] is not True or g['pid'] != process.pid or g['token'] != token:
            raise ValueError('setup network guard missing: '+label)
        if control:
            if not any(a['kind']=='network' and a['pid']==process.pid and a['token']==token for a in row['attempts']):
                raise ValueError('setup network control was not exercised')
        elif any(a['kind']!='local_capability_denied' for a in row['attempts']):
            raise ValueError('setup attempted network: '+label)
    return row


def qualify_mode(mode, base, *, root, output, before, scenario_runner=None, scenario_validator=None):
    """Qualify an installation; optional callbacks reuse setup for provider workflows."""
    scenario_runner = run_scenario if scenario_runner is None else scenario_runner
    scenario_validator = scenario_passed if scenario_validator is None else scenario_validator
    base.mkdir(mode=0o700)
    output.mkdir()
    source=base/'source'
    expected=copy_sources(root, source)
    if expected != before:
        raise ValueError('source changed before '+mode)
    audit=base/'setup audit'; audit.mkdir(mode=0o700)
    (audit/'sitecustomize.py').write_text(SETUP_GUARD, encoding='utf-8')
    home=base/'home'; home.mkdir(mode=0o700)
    env=offline_environment(dict(os.environ, QUEUETIE_PYTHON=sys.executable))
    env.pop('PYTHONPATH', None)
    env.update(HOME=str(home), XDG_CONFIG_HOME=str(home/'config'), XDG_STATE_HOME=str(home/'state'))
    records=[]

    def setup(label, argv, cwd=base, **kwargs):
        return setup_command(label, argv, cwd=cwd, env=env, audit=audit, output=output, records=records, **kwargs)

    # Positive control exercises the setup guard before any build/install work.
    setup('network-control', [sys.executable,'-B','-c','import socket;socket.getaddrinfo("localhost",80)'],
          expected=1, control=True)
    artifacts={}
    wrapper_stamp=None
    startup=None
    if mode=='source':
        python=Path(sys.executable)
        command=[python,'-B','-m','queuetie']
        package=source/'src/queuetie'
        env['PYTHONPATH']=str(source/'src')
        expected_prefix=sys.prefix
    elif mode=='wrapper':
        if (source/'.venv').exists():
            raise ValueError('wrapper must start without an environment')
        # Bootstrap's -I intentionally ignores startup instrumentation. Runtime
        # dependencies are empty; pip/index use is disabled in its environment.
        # The actual wrapper-exec CLI is fully audited by the scenario hook.
        dependencies=[s for s in (source/'requirements.txt').read_text().splitlines()
                      if s.strip() and not s.lstrip().startswith('#')]
        if dependencies:
            raise ValueError('offline wrapper bootstrap requires provisioned local dependencies')
        setup('fresh-wrapper', [source/'queuetie','--version'], guarded=False)
        marker=source/'.venv/.queuetie-bootstrap.json'
        wrapper_stamp=(marker.read_bytes(), marker.stat().st_mtime_ns)
        python=source/'.venv/bin/python'
        command=[source/'queuetie']
        package=source/'src/queuetie'
        startup=source/'src'
        expected_prefix=str(source/'.venv')
    elif mode=='wheel':
        dist=base/'distributions'; dist.mkdir()
        setup('build-sdist', [sys.executable,'-B','-c',
              'from setuptools.build_meta import build_sdist;import sys;build_sdist(sys.argv[1])',dist], source)
        sdist,=dist.glob('*.tar.gz')
        unpacked=extract_sdist(sdist,base/'sdist extraction',expected)
        setup('build-wheel-from-sdist', [sys.executable,'-B','-c',
              'from setuptools.build_meta import build_wheel;import sys;build_wheel(sys.argv[1])',dist], unpacked)
        wheel,=dist.glob('*.whl')
        environment=base/'isolated wheel'
        setup('create-venv',[sys.executable,'-B','-m','venv',environment])
        python=environment/'bin/python'
        setup('install-wheel',[python,'-B','-m','pip','install','--no-index','--no-deps',
                               '--disable-pip-version-check',wheel])
        probe=setup('installed-origin',[python,'-B','-c',
            'import json,queuetie,sys;print(json.dumps(dict(package=queuetie.__file__,prefix=sys.prefix,path=sys.path)))'])
        origin=json.loads(probe['stdout'])
        package=Path(origin['package']).resolve().parent
        # Python reports canonical prefixes/packages (macOS /private/var/...);
        # compare identities rather than this run's temporary spelling.
        if Path(environment).resolve() not in package.parents or not same_path(origin['prefix'],environment):
            raise ValueError('wheel origin is not the isolated installation')
        command=[environment/'bin/queuetie']
        expected_prefix=str(environment)
        artifacts=dict(sdist_sha256=digest(sdist.read_bytes()),wheel_sha256=digest(wheel.read_bytes()),
                       verified_sdist_inputs=len(expected),built_from_verified_sdist=True)
    else:
        raise ValueError('unknown launch mode')
    package_before=snapshot(package)
    scenario=scenario_runner(command,base/'scenario',env=env,python=python,startup_directory=startup,
                          report_path=output/'scenario.json')
    if not scenario_validator(scenario):
        raise ValueError('partial or failed scenario: '+mode)
    for row in [*scenario['commands'], *scenario['controls']]:
        g=row['guard']
        if Path(g['package']).resolve()!=package.resolve() or not same_path(g['prefix'],expected_prefix):
            raise ValueError('incorrect actual command origin: '+mode)
        if mode=='wheel' and any(str(root) in p or str(source) in p for p in g['sys_path']):
            raise ValueError('installed CLI inherited a source PYTHONPATH')
    reused=None
    if mode=='wrapper':
        setup('reused-wrapper',[source/'queuetie','--version'],guarded=False)
        reused=wrapper_stamp==(marker.read_bytes(),marker.stat().st_mtime_ns)
        if not reused:
            raise ValueError('wrapper rewrote its bootstrap receipt')
    unchanged=expected==manifest(source) and package_before==snapshot(package) and before==manifest(root)
    report=dict(schema_version=1, mode=mode, passed=unchanged, source_inputs_unchanged=unchanged,
        package=str(package), python=str(python), prefix=expected_prefix,
        commands=len(scenario['commands']), checks=len(scenario['checks']),
        barriers=len(scenario['barriers']), controls=len(scenario['controls']),
        source_imports_absent=mode=='wheel', wrapper_reused=reused,
        artifacts=artifacts, setup_commands=records,
        scenario_sha256=digest((output/'scenario.json').read_bytes()))
    save_json(output/'result.json',report)
    if not unchanged:
        raise ValueError('qualification changed source or installed package inputs')
    return report


def same_path(a, b):
    return os.path.realpath(a)==os.path.realpath(b)


def verify(output, *, mode='all', root=ROOT):
    root,output=Path(root).resolve(),Path(output).resolve()
    if mode not in (*MODES,'all'):
        raise ValueError('unknown mode: '+str(mode))
    if output==root or root in output.parents and output.relative_to(root).parts[0] not in {'build','verification'}:
        raise ValueError('evidence belongs outside source inputs or under build/verification')
    output.mkdir(parents=True,exist_ok=False)
    modes=MODES if mode=='all' else (mode,)
    before=manifest(root)
    save_json(output/'inputs.json',before)
    report=dict(schema_version=1,task='16.08',passed=False,status='running',modes=list(modes),runs={},
        source=str(root),uid=os.geteuid(),started_at=datetime.now(timezone.utc).isoformat(),
        scope='local-synthetic-model-cli-integration',full_suite=False,
        phases=list(PHASES),checks=list(CHECKS),barriers=list(BARRIERS),controls=list(CONTROLS))
    save_json(output/'result.json',report)
    try:
        # Only wheel mode builds packages; source and wrapper modes need no
        # build backend from requirements-dev.txt (44.14).
        identity,problems=preflight(bash='/bin/bash',build_dependencies='wheel' in modes)
        report.update(environment=identity,setup_errors=problems)
        report['platform_rows']=platform_rows(root,identity)
        if problems:
            report['status']='setup_error'
            return report
        with tempfile.TemporaryDirectory(prefix='queuetie model CLI qualification ') as directory:
            for selected in modes:
                report['runs'][selected]=qualify_mode(selected,Path(directory)/selected,
                    root=root,output=output/selected,before=before)
                save_json(output/'result.json',report)
        report['passed']=set(report['runs'])==set(modes) and all(r['passed'] for r in report['runs'].values())
        report['status']='passed' if report['passed'] else 'failed'
        report['platform_rows']=platform_rows(root,identity,local_passed=report['passed'])
    except KeyboardInterrupt:
        report.update(passed=False,status='interrupted')
    except Exception as error:
        report.update(passed=False,status='failed',message=str(error),traceback=traceback.format_exc())
    finally:
        report['source_inputs_unchanged']=before==manifest(root)
        if not report['source_inputs_unchanged']:
            report.update(passed=False,status='failed',message='source changed during qualification')
        if 'environment' in report:
            report['platform_rows']=platform_rows(root,report['environment'],local_passed=report['passed'])
        report['finished_at']=datetime.now(timezone.utc).isoformat()
        save_json(output/'result.json',report)
    return report


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--mode',choices=(*MODES,'all'),default='all')
    args=parser.parse_args(argv)
    try:
        report=verify(args.output,mode=args.mode)
    except (OSError,ValueError) as error:
        parser.error(str(error))
    print(json.dumps(dict(passed=report['passed'],status=report['status'],report=str(args.output/'result.json'))))
    return 0 if report['passed'] else 130 if report['status']=='interrupted' else 1


if __name__=='__main__':
    raise SystemExit(main())
