#!/usr/bin/env python3
"""Qualify frozen DeepSeek behavior from source, a fresh wrapper and an isolated wheel.

Uses available local build tools with no dependency downloads. This is offline
syntax and capability qualification, never account or live service verification.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import traceback

from release_support import manifest, same_location, save_json
from verify_model_cli import MODES, qualify_mode, platform_rows
from verify_platform import preflight

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
from deepseek_cli_scenario import run_scenario, scenario_passed, PHASES, CHECKS
from deepseek_cli_support import same_json, strict_json_loads


SETUP_STEPS = {
    'source': ('network-control',),
    'wrapper': ('network-control', 'fresh-wrapper', 'reused-wrapper'),
    'wheel': ('network-control', 'build-sdist', 'build-wheel-from-sdist',
              'create-venv', 'install-wheel', 'installed-origin'),
}


def validate_launch_evidence(path: Path, launch_result: dict, scenario: dict, mode: str) -> None:
    """Recheck mode-specific setup and origins from the retained observations.

    Paths describe a completed run whose temporary files may already be gone;
    compare them lexically rather than resolving them against this filesystem.
    These are consistency checks on recorded execution, not authentication of
    an arbitrary report or an independent rerun of its commands.
    """
    def require(condition, message):
        if not condition:
            raise ValueError('invalid DeepSeek launch evidence: ' + message)

    setup = strict_json_loads(Path(path).with_name('setup-commands.json').read_bytes())
    require(same_json(setup, launch_result.get('setup_commands')),
            'persisted setup commands disagree with launch result')
    require(type(setup) is list and all(type(row) is dict for row in setup)
            and [row.get('label') for row in setup] == list(SETUP_STEPS[mode]),
            'setup steps do not establish requested ' + mode + ' mode')
    for row in setup:
        control = row['label'] == 'network-control'
        guarded = row['label'] not in ('fresh-wrapper', 'reused-wrapper')
        require(same_json([row['exit_code'], row['expected']], [1, 1] if control else [0, 0]),
                'setup command did not achieve its required outcome: ' + row['label'])
        require(type(row['pid']) is int and row['pid'] > 0
                and type(row['argv']) is list and bool(row['argv'])
                and all(type(arg) is str and arg for arg in row['argv'])
                and type(row['cwd']) is str and Path(row['cwd']).is_absolute(),
                'setup process identity or command is missing: ' + row['label'])
        require(row['guarded'] is guarded and row['control'] is control,
                'setup control classification changed: ' + row['label'])
        if guarded:
            guard = row['guard']
            require(type(guard) is dict and guard['active'] is True
                    and type(guard['pid']) is int and guard['pid'] == row['pid']
                    and type(guard['token']) is str and bool(guard['token']),
                    'setup guard does not identify its process: ' + row['label'])
            require(type(row['attempts']) is list and all(
                attempt['token'] == guard['token'] and type(attempt['pid']) is int
                and attempt['pid'] > 0
                and attempt['kind'] == ('network' if control else 'local_capability_denied')
                for attempt in row['attempts']), 'unexpected setup network activity: ' + row['label'])
            if control:
                require(any(attempt['pid'] == row['pid'] for attempt in row['attempts']),
                        'setup network control was not exercised')
        else:
            require(row['guard'] is None and row['attempts'] == [],
                    'unguarded wrapper setup has unrelated guard observations')

    steps = {row['label']: row for row in setup}
    base = Path(steps['network-control']['cwd'])
    source = base / 'source'
    build_python = steps['network-control']['argv'][0]
    python, prefix, package = (launch_result[key] for key in ('python', 'prefix', 'package'))
    require(all(type(value) is str and Path(value).is_absolute() for value in (python, prefix, package)),
            'runtime origins must be absolute observed paths')
    forbidden_sources = [ROOT / 'src', source / 'src']
    if mode == 'source':
        require(python == build_python and Path(package) == source / 'src/queuetie',
                'source runtime disagrees with its setup directory')
        command = [python, '-B', '-m', 'queuetie']
        require(launch_result['artifacts'] == {}, 'source run claims distribution artifacts')
    elif mode == 'wrapper':
        wrapper = str(source / 'queuetie')
        require(all(steps[label]['argv'] == [wrapper, '--version']
                    and Path(steps[label]['cwd']) == base
                    for label in ('fresh-wrapper', 'reused-wrapper')),
                'fresh and reused wrapper receipts identify different launchers')
        require(Path(prefix) == source / '.venv' and Path(python) == Path(prefix) / 'bin/python'
                and Path(package) == source / 'src/queuetie',
                'wrapper runtime is not its bootstrapped source environment')
        command = [wrapper]
        require(launch_result['artifacts'] == {}, 'wrapper run claims distribution artifacts')
    else:
        create, install = steps['create-venv'], steps['install-wheel']
        require(create['argv'] == [build_python, '-B', '-m', 'venv', prefix]
                and Path(python) == Path(prefix) / 'bin/python',
                'wheel runtime disagrees with the created environment')
        require(len(install['argv']) == 9 and install['argv'][:-1] ==
                [python, '-B', '-m', 'pip', 'install', '--no-index', '--no-deps', '--disable-pip-version-check'],
                'wheel was not installed without dependency downloads into the observed environment')
        distribution = Path(install['argv'][-1])
        require(distribution.suffix == '.whl' and distribution.is_absolute(), 'installed wheel path is missing')
        require(Path(steps['build-sdist']['cwd']) == source
                and steps['build-sdist']['argv'][:3] == [build_python, '-B', '-c']
                and steps['build-wheel-from-sdist']['argv'][:3] == [build_python, '-B', '-c']
                and all(Path(steps[label]['argv'][-1]) == distribution.parent
                        for label in ('build-sdist', 'build-wheel-from-sdist')),
                'sdist and wheel setup do not identify the installed distribution')
        delivered = Path(steps['build-wheel-from-sdist']['cwd'])
        require(delivered != source and base in delivered.parents,
                'wheel build did not use the separate delivered sdist')
        forbidden_sources.append(delivered / 'src')
        origin = strict_json_loads(steps['installed-origin']['stdout'])
        require(steps['installed-origin']['argv'][:3] == [python, '-B', '-c']
                and same_location(origin['prefix'], prefix)
                and same_location(str(Path(origin['package']).parent), package)
                and Path(prefix).resolve() in Path(package).resolve().parents,
                'installed-origin observation disagrees with wheel runtime')
        artifacts = launch_result['artifacts']
        require(artifacts['built_from_verified_sdist'] is True
                and type(artifacts['verified_sdist_inputs']) is int and artifacts['verified_sdist_inputs'] > 0
                and all(type(artifacts[key]) is str and len(artifacts[key]) == 64
                        and all(c in '0123456789abcdef' for c in artifacts[key])
                        for key in ('sdist_sha256', 'wheel_sha256')),
                'verified sdist and wheel artifact identities are missing')
        command = [str(Path(prefix) / 'bin/queuetie')]

    probe = scenario['probes'][0]
    for row in [*scenario['commands'], *scenario['controls'], probe]:
        guard = row['guard']
        require(all(same_location(observed, launched) for observed, launched in
                    zip([guard['package'], guard['executable'], guard['prefix']], [package, python, prefix])),
                'command or probe used a different package/interpreter')
        expected = [python, '-B'] if row is probe else (
            [python, '-B', '-c'] if row.get('control') else command)
        require(type(row['argv']) is list and len(row['argv']) > len(expected)
                and row['argv'][:len(expected)] == expected,
                'command or probe argv does not use the requested launcher')
        if mode == 'wheel':
            # The direct probe intentionally imports the external test oracle;
            # only paths that can import source queuetie are excluded here.
            paths = [*guard['sys_path'], *(probe['result']['sys_path'] if row is probe else [])]
            require(all(type(item) is str and not any(
                Path(item) == source_path or source_path in Path(item).parents
                for source_path in forbidden_sources) for item in paths),
                'wheel execution includes a source-package import path')
    if mode != 'source':
        require(not any(probe['result']['vendor_sdk_present'].values()),
                'isolated environment unexpectedly contains a vendor SDK')


def agrees(key, launched, observed):
    """Path identities may differ only in spelling; everything else exactly."""
    if key in ('python', 'prefix', 'package'):
        return same_location(launched, observed)
    return same_json(launched, observed)


def read_qualified_scenario(path: Path, launch_result: dict, *, mode: str | None = None) -> dict:
    """Bind launch identity and success to complete, exact persisted receipts.

    The caller supplies the requested mode during qualification. A source run
    cannot stand in for wrapper/wheel coverage merely by relabelling its result.
    The optional default keeps detached single-mode receipt review convenient.
    """
    if mode is None:
        mode = launch_result.get('mode')
    if type(mode) is not str or mode not in MODES:
        raise ValueError('unknown DeepSeek launch mode')
    raw = Path(path).read_bytes()
    scenario = strict_json_loads(raw)
    if not scenario_passed(scenario):
        raise ValueError('incomplete persisted DeepSeek scenario receipts')
    probe = scenario['probes'][0]['result']
    expected = dict(
        schema_version=1, passed=True, source_inputs_unchanged=True,
        mode=mode, python=probe['executable'], prefix=probe['prefix'],
        source_imports_absent=mode == 'wheel',
        wrapper_reused=True if mode == 'wrapper' else None,
        package=scenario['package'], commands=len(scenario['commands']),
        checks=len(scenario['checks']), barriers=len(scenario['barriers']),
        controls=len(scenario['controls']), scenario_sha256=hashlib.sha256(raw).hexdigest(),
    )
    for key, value in expected.items():
        if key not in launch_result or not agrees(key, launch_result[key], value):
            raise ValueError('persisted DeepSeek scenario disagrees with launch result: ' + key)
    derived = dict(
        direct_cases=len(scenario['probes'][0]['result']['cases']),
        worker_cases=sum(row['cases'] for row in scenario['corpus']),
        worker_attempts=sum(row['attempts'] for row in scenario['corpus']),
        vendor_sdk_present=scenario['probes'][0]['result']['vendor_sdk_present'],
    )
    for key, value in derived.items():
        if key in launch_result and not same_json(launch_result[key], value):
            raise ValueError('persisted DeepSeek scenario disagrees with launch result: ' + key)
    try:
        validate_launch_evidence(path, launch_result, scenario, mode)
    except (KeyError, TypeError, AttributeError, IndexError) as error:
        raise ValueError('invalid DeepSeek launch evidence: malformed setup or origin observation') from error
    return scenario


def verify(output: Path, *, mode: str = 'all', root: Path = ROOT) -> dict:
    root, output = Path(root).resolve(), Path(output).resolve()
    if mode not in (*MODES, 'all'):
        raise ValueError('unknown launch mode')
    if output == root or root in output.parents and output.relative_to(root).parts[0] not in {'build', 'verification'}:
        raise ValueError('evidence belongs outside source inputs or under build/verification')
    output.mkdir(parents=True, exist_ok=False)
    before = manifest(root)
    save_json(output / 'inputs.json', before)
    modes = MODES if mode == 'all' else (mode,)
    report = dict(
        schema_version=1, task='21.03', passed=False, status='running', modes=list(modes), runs={},
        source=str(root), uid=os.geteuid(), started_at=datetime.now(timezone.utc).isoformat(),
        scope='frozen-offline-deepseek-provider', live_service_verified=False, full_suite=False,
        phases=list(PHASES), checks=list(CHECKS),
    )
    save_json(output / 'result.json', report)
    try:
        identity, problems = preflight(bash='/bin/bash')
        report.update(environment=identity, setup_errors=problems)
        if problems:
            report['status'] = 'setup_error'
            return report
        with tempfile.TemporaryDirectory(prefix='queuetie DeepSeek qualification ') as temporary:
            for selected in modes:
                result = qualify_mode(
                    selected, Path(temporary) / selected, root=root, output=output / selected,
                    before=before, scenario_runner=run_scenario, scenario_validator=scenario_passed,
                )
                try:
                    scenario = read_qualified_scenario(output / selected / 'scenario.json', result, mode=selected)
                    probe = scenario['probes'][0]['result']
                    if selected in ('wrapper', 'wheel') and any(probe['vendor_sdk_present'].values()):
                        raise ValueError('isolated environment unexpectedly contains a vendor SDK')
                    result.update(
                        direct_cases=len(probe['cases']),
                        worker_cases=sum(row['cases'] for row in scenario['corpus']),
                        worker_attempts=sum(row['attempts'] for row in scenario['corpus']),
                        vendor_sdk_present=probe['vendor_sdk_present'],
                    )
                except Exception as error:
                    result.update(passed=False, status='failed', message=str(error))
                    report['runs'][selected] = result
                    save_json(output / selected / 'result.json', result)
                    raise
                save_json(output / selected / 'result.json', result)
                report['runs'][selected] = result
                save_json(output / 'result.json', report)
        report['passed'] = set(report['runs']) == set(modes) and all(row['passed'] for row in report['runs'].values())
        report['status'] = 'passed' if report['passed'] else 'failed'
    except KeyboardInterrupt:
        report.update(passed=False, status='interrupted')
    except Exception as error:
        report.update(passed=False, status='failed', message=str(error), traceback=traceback.format_exc())
    finally:
        report['source_inputs_unchanged'] = before == manifest(root)
        if not report['source_inputs_unchanged']:
            report.update(passed=False, status='failed', message='source inputs changed during qualification')
        if 'environment' in report:
            report['platform_rows'] = platform_rows(root, report['environment'], local_passed=report['passed'])
        report['finished_at'] = datetime.now(timezone.utc).isoformat()
        save_json(output / 'result.json', report)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--mode', choices=(*MODES, 'all'), default='all')
    args = parser.parse_args(argv)
    try:
        report = verify(args.output, mode=args.mode)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(dict(passed=report['passed'], status=report['status'], report=str(args.output / 'result.json'))))
    return 0 if report['passed'] else 130 if report['status'] == 'interrupted' else 1


if __name__ == '__main__':
    raise SystemExit(main())
