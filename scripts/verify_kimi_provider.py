#!/usr/bin/env python3
"""Qualify frozen Kimi behavior from source, a fresh wrapper and an isolated wheel.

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
from kimi_cli_scenario import run_scenario, scenario_passed, PHASES, CHECKS
from kimi_cli_support import same_json, strict_json_loads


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
        raise ValueError('unknown Kimi launch mode')
    raw = Path(path).read_bytes()
    scenario = strict_json_loads(raw)
    if not scenario_passed(scenario):
        raise ValueError('incomplete persisted Kimi scenario receipts')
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
            raise ValueError('persisted Kimi scenario disagrees with launch result: ' + key)
    derived = dict(
        direct_cases=len(scenario['probes'][0]['result']['cases']),
        worker_cases=sum(row['cases'] for row in scenario['corpus']),
        worker_attempts=sum(row['attempts'] for row in scenario['corpus']),
        vendor_sdk_present=scenario['probes'][0]['result']['vendor_sdk_present'],
    )
    for key, value in derived.items():
        if key in launch_result and not same_json(launch_result[key], value):
            raise ValueError('persisted Kimi scenario disagrees with launch result: ' + key)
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
        schema_version=1, task='20.03', passed=False, status='running', modes=list(modes), runs={},
        source=str(root), uid=os.geteuid(), started_at=datetime.now(timezone.utc).isoformat(),
        scope='frozen-offline-kimi-provider', live_service_verified=False, full_suite=False,
        phases=list(PHASES), checks=list(CHECKS),
    )
    save_json(output / 'result.json', report)
    try:
        identity, problems = preflight(bash='/bin/bash')
        report.update(environment=identity, setup_errors=problems)
        if problems:
            report['status'] = 'setup_error'
            return report
        with tempfile.TemporaryDirectory(prefix='queuetie Kimi qualification ') as temporary:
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
