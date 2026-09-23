#!/usr/bin/env python3
"""Record the same plugin-free model workflow from source, fresh wrapper and wheel.

This is focused qualification, not the full suite or a multi-platform release.
Uses only local build dependencies; no package-index access or provider execution.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
import subprocess
from pathlib import Path, PurePosixPath
import sys
import tarfile
import tempfile
import traceback

from release_support import (clean_environment, copy_sources, digest, manifest,
                             run_process, save_json)
from verify_platform import preflight

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tests'))
from model_structural_scenario import PHASES, run_scenario

MODES = ('source', 'wrapper', 'wheel')


def scenario_passed(result):
    """A result is evidence only if every phase and every observed command passed."""
    if (not isinstance(result, dict) or result.get('passed') is not True
            or result.get('phases') != list(PHASES)
            or result.get('provider_guard_active') is not True
            or result.get('candidates_unchanged') is not True
            or not isinstance(result.get('commands'), list) or not result['commands']):
        return False
    for row in result['commands']:
        if (not isinstance(row, dict) or type(row.get('pid')) is not int
                or type(row.get('exit_code')) is not int or type(row.get('expected')) is not int
                or row['exit_code'] != row['expected'] or not row.get('argv')
                or row.get('phase') not in PHASES or not isinstance(row.get('guard'), dict)
                or row['guard'].get('pid') != row['pid'] or row['guard'].get('active') is not True
                or not row['guard'].get('token')):
            return False
    return {row['phase'] for row in result['commands']} == set(PHASES)


def extract_sdist(archive, destination, expected):
    """Extract only ordinary members and verify every maintained source input."""
    destination = Path(destination)
    destination.mkdir(exist_ok=False)
    with tarfile.open(archive) as bundle:
        members = bundle.getmembers()
        prefixes = set()
        seen = set()
        for member in members:
            path = PurePosixPath(member.name)
            if (path.is_absolute() or '..' in path.parts or not path.parts or
                    not (member.isdir() or member.isfile()) or member.name in seen):
                raise ValueError('unsafe or duplicate sdist member: '+member.name)
            seen.add(member.name)
            prefixes.add(path.parts[0])
        if len(prefixes) != 1:
            raise ValueError('sdist must have exactly one source root')
        prefix = next(iter(prefixes))
        for relative, entry in expected.items():
            member = bundle.getmember(prefix+'/'+relative)
            if (not member.isfile() or digest(bundle.extractfile(member).read()) != entry['sha256']
                    or member.size != entry['size'] or member.mode & 0o777 != entry['mode']):
                raise ValueError('sdist source mismatch: '+relative)
        for member in members:
            path = destination.joinpath(*PurePosixPath(member.name).parts)
            if member.isdir():
                path.mkdir(parents=True, exist_ok=True)
            else:
                path.parent.mkdir(parents=True, exist_ok=True)
                with path.open('xb') as stream:
                    stream.write(bundle.extractfile(member).read())
                path.chmod(member.mode & 0o777)
    return destination/prefix


def verify(output, *, mode='all', root=ROOT):
    root, output = Path(root).resolve(), Path(output).resolve()
    if mode not in (*MODES, 'all'):
        raise ValueError('unknown launch mode: '+str(mode))
    if output == root or root in output.parents and output.relative_to(root).parts[0] not in {'build','verification'}:
        raise ValueError('evidence belongs outside source inputs or under build/verification')
    output.mkdir(parents=True, exist_ok=False)
    chosen = MODES if mode == 'all' else (mode,)
    report = dict(schema_version=1, task='13.08', scope='structural-model-metadata-only',
                  passed=False, status='running', modes=list(chosen), runs={}, build_commands=[],
                  source=str(root), started_at=datetime.now(timezone.utc).isoformat(), uid=os.getuid())
    save_json(output/'result.json', report)
    before = None
    try:
        identity, problems = preflight(bash='/bin/bash')
        report.update(environment=identity, setup_errors=problems)
        if problems:
            report['status'] = 'setup_error'
            return report
        before = manifest(root)
        save_json(output/'inputs.json', before)
        report['source_manifest_sha256'] = digest(json.dumps(before, sort_keys=True).encode())
        with tempfile.TemporaryDirectory(prefix='queuetie native qualification ') as temporary:
            base = Path(temporary)
            env = clean_environment(python=sys.executable)
            for selected in chosen:
                source = base/(selected+' source')
                expected = copy_sources(root, source)
                if expected != before:
                    raise ValueError('source drift before '+selected)
                settings = dict(env)
                startup = None
                if selected == 'source':
                    settings['PYTHONPATH'] = str(source/'src')
                    command, package = [sys.executable, '-m', 'queuetie'], source/'src/queuetie'
                elif selected == 'wrapper':
                    command, package, startup = [source/'queuetie'], source/'src/queuetie', source/'src'
                    if (source/'.venv').exists():
                        raise ValueError('wrapper acceptance must start without a venv')
                else:
                    distributions = base/'distributions'; distributions.mkdir()

                    def build(label, argv, cwd):
                        result = run_process(argv, cwd=cwd, env=env, log=output/(label+'.log'), timeout=180)
                        report['build_commands'].append(dict(label=label, cwd=str(cwd), **result))
                        save_json(output/'result.json', report)
                        if result['exit_code'] or result['outcome'] != 'exited':
                            raise ValueError('build command failed: '+label)

                    build('build-sdist', [sys.executable, '-c',
                        'from setuptools.build_meta import build_sdist; import sys; build_sdist(sys.argv[1])',
                        str(distributions)], source)
                    sdist, = distributions.glob('*.tar.gz')
                    delivered = extract_sdist(sdist, base/'unpacked sdist', expected)
                    build('build-wheel', [sys.executable, '-c',
                        'from setuptools.build_meta import build_wheel; import sys; build_wheel(sys.argv[1])',
                        str(distributions)], delivered)
                    wheel, = distributions.glob('*.whl')
                    venv = base/'isolated installation'
                    build('create-venv', [sys.executable, '-m', 'venv', str(venv)], base)
                    python = venv/'bin/python'
                    build('install-wheel', [python, '-m', 'pip', 'install', '--no-index', '--no-deps',
                                           '--disable-pip-version-check', wheel], base)
                    build('installed-origin', [python, '-c',
                        'import json,sys,queuetie; print(json.dumps({"module":queuetie.__file__,"prefix":sys.prefix,"path":sys.path}))'], base)
                    lines = (output/'installed-origin.log').read_text(encoding='utf-8').splitlines()
                    origin = json.loads(lines[-1])
                    package = Path(origin['module']).parent
                    if not package.is_relative_to(venv) or any(str(source) in p or str(root) in p for p in origin['path']):
                        raise ValueError('installed runtime escaped the isolated wheel')
                    report['installed_origin'] = origin
                    report['distributions'] = {p.name: dict(sha256=digest(p.read_bytes()), bytes=p.stat().st_size)
                                               for p in (sdist, wheel)}
                    command = [venv/'bin/queuetie']
                value = run_scenario(command, base/(selected+' project'), env=settings,
                                     package_directory=package, startup_directory=startup,
                                     report_path=output/(selected+'.json'))
                unchanged = manifest(source) == expected
                report['runs'][selected] = dict(passed=scenario_passed(value) and unchanged,
                    report=selected+'.json', command_count=len(value['commands']),
                    phases=value['phases'], inputs_unchanged=unchanged,
                    report_sha256=digest((output/(selected+'.json')).read_bytes()))
                if selected == 'wrapper':
                    report['runs'][selected]['fresh_wrapper_created'] = (source/'.venv/.queuetie-bootstrap.json').is_file()
                    if not report['runs'][selected]['fresh_wrapper_created']:
                        raise ValueError('wrapper did not bootstrap its own environment')
                if not report['runs'][selected]['passed']:
                    raise ValueError('failed structural acceptance: '+selected)
                save_json(output/'result.json', report)
        report['source_inputs_unchanged'] = before == manifest(root)
        report['passed'] = report['source_inputs_unchanged'] and set(report['runs']) == set(chosen)
        report['status'] = 'passed' if report['passed'] else 'failed'
    except KeyboardInterrupt:
        report.update(status='interrupted', passed=False)
    except (AssertionError, OSError, ValueError, KeyError, tarfile.TarError, subprocess.SubprocessError) as error:
        report.update(status='failed', passed=False, message=str(error), traceback=traceback.format_exc())
    finally:
        if before is not None:
            report['source_inputs_unchanged'] = before == manifest(root)
            if not report['source_inputs_unchanged']:
                report.update(passed=False, status='failed', message='source inputs changed during qualification')
        report['finished_at'] = datetime.now(timezone.utc).isoformat()
        save_json(output/'result.json', report)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--output', type=Path, required=True, help='new evidence directory; never overwrites prior results')
    parser.add_argument('--mode', choices=('all', *MODES), default='all', help='all launch forms by default')
    args = parser.parse_args(argv)
    try:
        report = verify(args.output, mode=args.mode)
    except (OSError, ValueError) as error:
        print('verify_model_metadata: '+str(error), file=sys.stderr)
        return 2
    print(json.dumps({k:v for k,v in report.items() if k not in {'traceback','build_commands'}}, indent=2))
    return 0 if report['passed'] else 130 if report['status'] == 'interrupted' else 1


if __name__ == '__main__':
    raise SystemExit(main())
