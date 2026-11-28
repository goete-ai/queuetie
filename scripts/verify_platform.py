#!/usr/bin/env python3
"""Execute one real release-platform row; never infer an unexecuted platform pass."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import importlib.util
from importlib import metadata
import json
import math
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile

from release_support import (clean_environment, copy_sources, digest, manifest,
                             run_process, save_json, selected_bash)

ROOT = Path(__file__).resolve().parents[1]


def _missing_modules(names):
    problems = []
    for name in names:
        try:
            found = importlib.util.find_spec(name) is not None
        except (ImportError, ValueError):
            found = False
        if not found:
            problems.append(f'Missing prerequisite module: {name}. See requirements-dev.txt and docs/PLATFORMS.md.')
    return problems


def build_dependency_problems(identity):
    """Check the setuptools and wheel that a real row needs to build its sdist and wheels.

    They come from requirements-dev.txt: CPython 3.12+ venvs and many system
    Pythons no longer bundle setuptools. Harness fixture rows, which build no
    package, replace this probe and nothing else (44.11).
    """
    # Modern setuptools supplies a vendored wheel fallback; probe the usable
    # backend after initialization rather than demanding a separate install.
    try:
        import setuptools  # noqa: F401 - initializes its declared backend dependencies
    except ImportError:
        pass
    problems = _missing_modules(('setuptools', 'wheel'))
    identity['build_dependencies'] = {}
    for name in ('setuptools', 'wheel'):
        try:
            version = metadata.version(name)
            identity['build_dependencies'][name] = version
            if name == 'setuptools' and int(version.split('.')[0]) < 68:
                problems.append('The build backend requires setuptools >= 68.')
        except (metadata.PackageNotFoundError, ValueError):
            problems.append(f'Cannot verify build dependency version: {name}.')
    return problems


def preflight(*, bash, expect_python=None, expect_system=None, expect_machine=None,
              build_dependencies=True):
    """Missing infrastructure is a setup error, not a skipped or passing test.

    Callers that build no sdist or wheel, such as model CLI qualification in
    only its source and wrapper modes, pass build_dependencies=False: the
    setuptools/wheel probe is skipped and recorded as not required (44.14).
    Every real platform row keeps the default and still requires the backend.
    """
    identity = dict(python=platform.python_version(), executable=sys.executable,
                    implementation=platform.python_implementation(), system=platform.system(),
                    platform=platform.platform(), machine=platform.machine(),
                    macos=platform.mac_ver()[0] or None,
                    uid=os.getuid() if hasattr(os, 'getuid') else None,
                    euid=os.geteuid() if hasattr(os, 'geteuid') else None)
    problems = []
    if sys.version_info < (3, 11):
        problems.append('Python 3.11 or newer is required.')
    if os.name != 'posix':
        problems.append('The release suite requires POSIX process groups, flock, and file replacement.')
    actual_python = '.'.join(map(str, sys.version_info[:2]))
    for expected, actual, name in ((expect_python, actual_python, 'Python'),
                                   (expect_system, identity['system'], 'system'),
                                   (expect_machine, identity['machine'], 'machine')):
        if expected is not None and expected != actual:
            problems.append(f'Expected {name} {expected}, actually running {actual}.')
    problems.extend(_missing_modules(('venv', 'ensurepip', 'fcntl')))
    if build_dependencies:
        problems.extend(build_dependency_problems(identity))
    else:
        identity['build_dependencies_required'] = False
    shell = shutil.which(str(bash))
    git = shutil.which('git')
    for name, executable, arguments in (
        ('bash', shell, ['--noprofile', '--norc', '-c', 'printf "%s" "$BASH_VERSION"']),
        ('git', git, ['--version']),
    ):
        identity[name] = {'path': executable, 'version': None}
        if not executable:
            problems.append(f'Missing executable: {name} ({bash if name == "bash" else name}).')
            continue
        try:
            value = subprocess.run([executable, *arguments], env=clean_environment(),
                                   text=True, encoding='utf-8', capture_output=True, timeout=15)
            if value.returncode or not value.stdout.strip():
                raise ValueError(value.stderr.strip() or 'empty or failed version probe')
            identity[name]['version'] = value.stdout.strip()
            if name == 'bash':
                version = tuple(int(x) for x in value.stdout.split('.')[:2])
                if version < (3, 2):
                    problems.append('Bash 3.2 or newer is required.')
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            problems.append(f'{name} version probe failed: {error}')
    return identity, problems


def suite_passed(report):
    """Require every discovered case, not just a self-reported success/count."""
    if not isinstance(report, dict) or not isinstance(report.get('counts'), dict):
        return False
    counts = report['counts']
    if not (type(report.get('schema_version')) is int and report['schema_version'] == 1
            and report.get('passed') is True and report.get('complete') is True
            and report.get('interrupted', False) is False and report.get('pattern') == 'test*.py'
            # A maintained narrower selection is never complete-suite evidence.
            and (report.get('selection') is None or report['selection'].get('complete_scope') is True)
            and type(counts.get('tests')) is int and counts['tests'] > 0
            and type(counts.get('discovered')) is int and counts['tests'] == counts['discovered']
            and all(type(counts.get(k)) is int and counts[k] == 0
                    for k in ('failures', 'errors', 'skipped', 'expected_failures', 'unexpected_successes'))):
        return False
    cases = report.get('cases')
    if not isinstance(cases, list) or len(cases) != counts['tests']:
        return False
    identifiers = set()
    for case in cases:
        if (not isinstance(case, dict) or not isinstance(case.get('id'), str)
                or not case['id'].strip() or case['id'] in identifiers
                or case.get('outcome') != 'passed'):
            return False
        identifiers.add(case['id'])
    if 'workers' in report:
        runs = report.get('runs')
        if (type(report['workers']) is not int or not 1 <= report['workers'] <= 8
                or report.get('exact_case_accounting') is not True
                or report.get('source_unchanged') is not True
                or report.get('platform_supervised') is not True
                or type(report.get('process_group')) is not int or report['process_group'] <= 0
                or not isinstance(runs, list) or not runs):
            return False
        modules = set()
        for run in runs:
            if (not isinstance(run, dict) or not isinstance(run.get('module'), str)
                    or not run['module'] or run['module'] in modules
                    or type(run.get('exit_code')) is not int or run['exit_code'] != 0
                    or run.get('outcome') != 'exited' or run.get('report_present') is not True
                    or run.get('supervised') is not True
                    or run.get('process_group') != report['process_group']):
                return False
            modules.add(run['module'])
        if modules != {name.split('.')[0] for name in identifiers}:
            return False
    return True


def suite_identity_matches(report, environment):
    """An expected row label or another runtime's receipt is not local evidence."""
    if not isinstance(report, dict) or not isinstance(environment, dict):
        return False
    return all(isinstance(environment.get(key), str) and bool(environment[key])
               and report.get(key) == environment[key]
               for key in ('python', 'executable', 'system', 'machine', 'platform'))


def verify(output, *, bash='/bin/bash', expect_python=None, expect_system=None,
           expect_machine=None, timeout=1800, workers=1, root=ROOT):
    if type(workers) is not int or not 1 <= workers <= 8:
        raise ValueError('workers must be an integer in 1..8')
    output, root = Path(output).resolve(), Path(root).resolve()
    # Never overwrite a prior report or place output among maintained inputs.
    if output == root or root in output.parents and output.relative_to(root).parts[0] not in {'build', 'verification'}:
        raise ValueError('output must be outside the sources, or under build/ or verification/')
    output.mkdir(parents=True, exist_ok=False)
    report = dict(schema_version=1, status='running', passed=False, workers=workers,
                  started_at=datetime.now(timezone.utc).isoformat(), source=str(root),
                  expected=dict(python=expect_python, system=expect_system, machine=expect_machine))
    save_json(output / 'result.json', report)
    try:
        identity, problems = preflight(bash=bash, expect_python=expect_python,
                                      expect_system=expect_system, expect_machine=expect_machine)
        report['environment'], report['setup_errors'] = identity, problems
        if problems:
            report['status'] = 'setup_error'
            return report
        before = manifest(root)
        report['source_manifest_sha256'] = digest(json.dumps(before, sort_keys=True).encode('utf-8'))
        report['input_count'] = len(before)
        save_json(output / 'inputs.json', before)
        with tempfile.TemporaryDirectory(prefix='queuetie platform row ') as directory:
            source = Path(directory) / 'source with spaces'
            copied = copy_sources(root, source)
            if copied != before:
                raise ValueError('source changed before the platform row started')
            with selected_bash(identity['bash']['path'], python=sys.executable) as env:
                if workers == 1:
                    command = [sys.executable, '-B', str(source / 'scripts/test.py'),
                               '--json-report', str(output / 'unittest.json')]
                else:
                    # Reuse the maintained fresh-process recorder: identical full
                    # discovery, exact per-case accounting, no merged/resumed runs.
                    command = [sys.executable, '-B', str(source / 'scripts/run_qualification.py'),
                               '--root', str(source), '--output', str(output / 'modules'),
                               '--workers', str(workers), '--timeout', str(math.ceil(timeout)),
                               '--platform-supervised']
                report['execution'] = run_process(command, cwd=source, env=env,
                                                  log=output / 'unittest.log', timeout=timeout)
                if workers > 1 and (output / 'modules/report.json').is_file():
                    # Preserve the raw recorder report and the stable row-level
                    # report location used by existing consumers. Never merge
                    # partial results or manufacture a successful summary.
                    suite = json.loads((output / 'modules/report.json').read_text(encoding='utf-8'))
                    save_json(output / 'unittest.json', suite)
            after = manifest(source)
            report['copied_inputs_unchanged'] = before == after
        report['source_inputs_unchanged'] = before == manifest(root)
        result_path = output / 'unittest.json'
        report['suite'] = json.loads(result_path.read_text(encoding='utf-8')) if result_path.exists() else None
        if result_path.exists():
            report['suite_report_sha256'] = digest(result_path.read_bytes())
        report['suite_identity_matches'] = suite_identity_matches(report['suite'], identity)
        report['supervision_matches'] = (workers == 1 or
            isinstance(report['suite'], dict) and report['suite'].get('process_group') == report['execution']['pid'])
        execution = report['execution']
        report['passed'] = (execution['exit_code'] == 0 and execution['outcome'] == 'exited'
                            and report['source_inputs_unchanged'] and report['copied_inputs_unchanged']
                            and report['suite_identity_matches'] and report['supervision_matches']
                            and suite_passed(report['suite'] or {}))
        report['status'] = ('passed' if report['passed'] else
                            execution['outcome'] if execution['outcome'] != 'exited' else 'failed')
    except KeyboardInterrupt:
        report.update(status='interrupted', passed=False, message='No complete row result is claimed.')
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        report.update(status='failed', passed=False, message=str(error))
    finally:
        report['finished_at'] = datetime.now(timezone.utc).isoformat()
        save_json(output / 'result.json', report)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--output', type=Path, required=True, help='new evidence directory; existing paths are never overwritten')
    parser.add_argument('--bash', default='/bin/bash', help='exact Bash used throughout the suite, including wrapper shebangs')
    parser.add_argument('--expect-python', help='expected major.minor, e.g. 3.11; mismatch is a setup error')
    parser.add_argument('--expect-system', choices=['Linux', 'Darwin'])
    parser.add_argument('--expect-machine', help='expected platform.machine(), e.g. x86_64 or arm64')
    parser.add_argument('--workers', type=int, choices=range(1, 9), default=1,
                        help='1 keeps sequential discovery; 2..8 reuse fresh per-module processes for the same full suite')
    parser.add_argument('--timeout', type=float, default=1800, help='whole-row hang guard in seconds, not a test-duration target')
    args = parser.parse_args(argv)
    if not 0 < args.timeout < float('inf'):
        parser.error('--timeout must be positive and finite')
    try:
        report = verify(args.output, bash=args.bash, expect_python=args.expect_python,
                        expect_system=args.expect_system, expect_machine=args.expect_machine,
                        timeout=args.timeout, workers=args.workers)
    except (OSError, ValueError) as error:
        print(f'verify_platform: {error}', file=sys.stderr)
        return 2
    print(json.dumps({k: report[k] for k in ('status', 'passed', 'environment') if k in report}, indent=2))
    print(f'Report: {args.output / "result.json"}')
    return 0 if report['passed'] else 130 if report['status'] == 'interrupted' else 1


if __name__ == '__main__':
    raise SystemExit(main())
