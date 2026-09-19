#!/usr/bin/env python3
"""Execute one real release-platform row; never infer an unexecuted platform pass."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import importlib.util
from importlib import metadata
import json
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


def preflight(*, bash, expect_python=None, expect_system=None, expect_machine=None):
    """Missing infrastructure is a setup error, not a skipped or passing test."""
    identity = dict(python=platform.python_version(), executable=sys.executable,
                    implementation=platform.python_implementation(), system=platform.system(),
                    platform=platform.platform(), machine=platform.machine(),
                    macos=platform.mac_ver()[0] or None)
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
    # Modern setuptools supplies a vendored wheel fallback; probe the usable
    # backend after initialization rather than demanding a separate install.
    try:
        import setuptools  # noqa: F401 - initializes its declared backend dependencies
    except ImportError:
        pass
    for name in ('venv', 'ensurepip', 'fcntl', 'setuptools', 'wheel'):
        try:
            found = importlib.util.find_spec(name) is not None
        except (ImportError, ValueError):
            found = False
        if not found:
            problems.append(f'Missing prerequisite module: {name}. See requirements-dev.txt and docs/PLATFORMS.md.')
    identity['build_dependencies'] = {}
    for name in ('setuptools', 'wheel'):
        try:
            version = metadata.version(name)
            identity['build_dependencies'][name] = version
            if name == 'setuptools' and int(version.split('.')[0]) < 68:
                problems.append('The build backend requires setuptools >= 68.')
        except (metadata.PackageNotFoundError, ValueError):
            problems.append(f'Cannot verify build dependency version: {name}.')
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
    """Release acceptance is stricter than unittest's treatment of skips/xfails."""
    if not isinstance(report, dict) or not isinstance(report.get('counts'), dict):
        return False
    counts = report['counts']
    return (type(report.get('schema_version')) is int and report['schema_version'] == 1 and report.get('passed') is True
            and report.get('complete') is True and report.get('pattern') == 'test*.py'
            and type(counts.get('tests')) is int and counts['tests'] > 0
            and type(counts.get('discovered')) is int and counts['tests'] == counts['discovered']
            and all(type(counts.get(k)) is int and counts[k] == 0
                    for k in ('failures', 'errors', 'skipped', 'expected_failures', 'unexpected_successes')))


def verify(output, *, bash='/bin/bash', expect_python=None, expect_system=None,
           expect_machine=None, timeout=1800, root=ROOT):
    output, root = Path(output).resolve(), Path(root).resolve()
    # Never overwrite a prior report or place output among maintained inputs.
    if output == root or root in output.parents and output.relative_to(root).parts[0] not in {'build', 'verification'}:
        raise ValueError('output must be outside the sources, or under build/ or verification/')
    output.mkdir(parents=True, exist_ok=False)
    report = dict(schema_version=1, status='running', passed=False,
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
                command = [sys.executable, '-B', str(source / 'scripts/test.py'),
                           '--json-report', str(output / 'unittest.json')]
                report['execution'] = run_process(command, cwd=source, env=env,
                                                  log=output / 'unittest.log', timeout=timeout)
            after = manifest(source)
            report['copied_inputs_unchanged'] = before == after
        report['source_inputs_unchanged'] = before == manifest(root)
        result_path = output / 'unittest.json'
        report['suite'] = json.loads(result_path.read_text(encoding='utf-8')) if result_path.exists() else None
        if result_path.exists():
            report['suite_report_sha256'] = digest(result_path.read_bytes())
        execution = report['execution']
        report['passed'] = (execution['exit_code'] == 0 and execution['outcome'] == 'exited'
                            and report['source_inputs_unchanged'] and report['copied_inputs_unchanged']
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
    parser.add_argument('--timeout', type=float, default=1800, help='whole-row hang guard in seconds, not a test-duration target')
    args = parser.parse_args(argv)
    if not 0 < args.timeout < float('inf'):
        parser.error('--timeout must be positive and finite')
    try:
        report = verify(args.output, bash=args.bash, expect_python=args.expect_python,
                        expect_system=args.expect_system, expect_machine=args.expect_machine,
                        timeout=args.timeout)
    except (OSError, ValueError) as error:
        print(f'verify_platform: {error}', file=sys.stderr)
        return 2
    print(json.dumps({k: report[k] for k in ('status', 'passed', 'environment') if k in report}, indent=2))
    print(f'Report: {args.output / "result.json"}')
    return 0 if report['passed'] else 130 if report['status'] == 'interrupted' else 1


if __name__ == '__main__':
    raise SystemExit(main())
