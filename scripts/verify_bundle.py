#!/usr/bin/env python3
"""Verify the exact ZIP, freshly extract it, and run its complete suite and wrapper."""
from __future__ import annotations

import argparse
import importlib.util
import json
import math
import os
import signal
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import sys
import tempfile
import unicodedata
import zipfile

from build_bundle import MANIFEST_NAME, REQUIRED
from release_support import digest, manifest, save_json, run_process, selected_bash, unique_object
from verify_platform import preflight, suite_identity_matches, suite_passed


def safe_name(name):
    path = PurePosixPath(name)
    if not name or path.is_absolute() or any(p in {'', '.', '..'} for p in name.split('/')):
        raise ValueError(f'unsafe archive path: {name!r}')
    if '\\' in name or ':' in name or any(ord(c) < 32 for c in name):
        raise ValueError(f'unsafe archive path: {name!r}')
    return path


def extract_verified(archive, destination):
    """Validate every member before writing any extracted code, then preserve modes."""
    destination = Path(destination)
    with zipfile.ZipFile(archive) as bundle:
        entries = bundle.infolist()
        names = [i.filename for i in entries]
        if len(names) != len(set(names)):
            raise ValueError('duplicate archive members')
        folded = [unicodedata.normalize('NFC', n).casefold() for n in names]
        if len(set(folded)) != len(folded):
            raise ValueError('archive paths collide on case-insensitive filesystems')
        paths = [safe_name(n) for n in names]
        roots = {p.parts[0] for p in paths}
        if len(roots) != 1 or any(len(p.parts) < 2 for p in paths):
            raise ValueError('archive must have one source root and regular file entries')
        prefix = next(iter(roots))
        if not re.fullmatch(r'queuetie-[0-9]+\.[0-9]+\.[0-9]+', prefix):
            raise ValueError('invalid bundle source root')
        info_by_name = {i.filename: i for i in entries}
        for info in entries:
            mode = info.external_attr >> 16
            if info.is_dir() or stat.S_IFMT(mode) != stat.S_IFREG or mode & 0o7000:
                raise ValueError(f'archive member is not an ordinary file: {info.filename}')
        index = json.loads(bundle.read(prefix + '/' + MANIFEST_NAME).decode('utf-8'), object_pairs_hook=unique_object)
        if (not isinstance(index, dict) or set(index) != {'schema', 'project', 'version', 'files'}
                or type(index['schema']) is not int or index['schema'] != 1
                or index['project'] != 'queuetie' or prefix != 'queuetie-' + str(index['version'])
                or not isinstance(index['files'], dict)):
            raise ValueError('invalid bundle manifest')
        files = index['files']
        if not REQUIRED <= files.keys():
            raise ValueError('bundle is missing required source, test, or self-tracking files')
        expected = {prefix + '/' + MANIFEST_NAME}
        for name, entry in files.items():
            safe_name(name)
            if (not isinstance(entry, dict) or set(entry) != {'sha256', 'size', 'mode'}
                    or not isinstance(entry['sha256'], str) or not re.fullmatch(r'[0-9a-f]{64}', entry['sha256'])
                    or type(entry['size']) is not int or entry['size'] < 0
                    or type(entry['mode']) is not int or not 0 <= entry['mode'] <= 0o777):
                raise ValueError(f'invalid manifest entry: {name}')
            expected.add(prefix + '/' + name)
        if expected != set(names):
            raise ValueError('manifest membership differs from archive membership')
        # Verify content identities and permission claims before creating files.
        for name, entry in files.items():
            full = prefix + '/' + name
            data = bundle.read(full)
            mode = info_by_name[full].external_attr >> 16
            if len(data) != entry['size'] or digest(data) != entry['sha256'] or mode & 0o777 != entry['mode']:
                raise ValueError(f'bundle content or mode mismatch: {name}')
        if files['queuetie']['mode'] & 0o111 != 0o111:
            raise ValueError('bundle wrapper is not executable')
        root = destination / prefix
        if root.exists():
            raise FileExistsError('refusing to replace an existing extraction')
        root.mkdir(parents=True)
        for info in entries:
            target = destination.joinpath(*PurePosixPath(info.filename).parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open('xb') as stream:
                stream.write(bundle.read(info))
            target.chmod((info.external_attr >> 16) & 0o777)
    return root, index


# The complete sequential suite takes hours on current hosts (0.21.0: well over
# 30 minutes); the bound still stops a hung run.
DEFAULT_TIMEOUT = 6 * 3600


def verify(archive, output, *, bash='/bin/bash', timeout=DEFAULT_TIMEOUT, workers=1):
    if type(workers) is not int or not 1 <= workers <= 8:
        raise ValueError('workers must be an integer in 1..8')
    archive, output = Path(archive).resolve(), Path(output).resolve()
    if not archive.is_file():
        raise ValueError('archive does not exist')
    output.mkdir(parents=True, exist_ok=False)
    report = dict(schema_version=1, passed=False, status='running', workers=workers, archive=str(archive),
                  archive_sha256=digest(archive.read_bytes()))
    save_json(output / 'result.json', report)
    try:
        identity, problems = preflight(bash=bash)
        report['environment'], report['setup_errors'] = identity, problems
        if problems:
            report['status'] = 'setup_error'
            return report
        with tempfile.TemporaryDirectory(prefix='queuetie exact bundle ') as directory:
            root, index = extract_verified(archive, Path(directory))
            report['files_verified'] = len(index['files'])
            report['version'] = index['version']
            before = manifest(root, evidence=True)
            with selected_bash(identity['bash']['path'], python=sys.executable) as env:
                report['commands'] = []
                wrapper = root / 'queuetie'
                def command(*args):
                    argv = [str(wrapper), *map(str, args)]
                    result = subprocess.run(argv, cwd=root, env=env, text=True, encoding='utf-8',
                                            capture_output=True, timeout=120)
                    report['commands'].append(dict(argv=argv, exit_code=result.returncode,
                                                   stdout=result.stdout, stderr=result.stderr))
                    if result.returncode:
                        raise ValueError(f'wrapper check failed: {result.stderr}')
                    return result.stdout
                if command('--version').strip() != 'queuetie ' + index['version']:
                    raise ValueError('wrapper reports the wrong version')
                marker = root / '.venv/.queuetie-bootstrap.json'
                stamp = marker.read_bytes(), marker.stat().st_mtime_ns
                command('--version')
                if stamp != (marker.read_bytes(), marker.stat().st_mtime_ns):
                    raise ValueError('second invocation did not reuse bootstrap state')
                report['fresh_venv_created_and_reused'] = True
                command('check', '--generated', '--strict-evidence')
                report['self_tracker'] = json.loads(command('status', '--json'))['data']
                report['next_recommendation'] = command('plan', '--id').strip()
                spec = importlib.util.spec_from_file_location('bundled_release_scenario', root/'tests/release_scenario.py')
                scenario = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(scenario)
                report['workflow'] = scenario.run_scenario([wrapper], Path(directory)/'walkthrough project', env=env)
                if workers == 1:
                    argv = [sys.executable, '-B', str(root/'scripts/test.py'),
                            '--json-report', str(output/'unittest.json')]
                else:
                    # The same full discovery and fresh module recorder used by
                    # platform rows, bounded by this owning process group.
                    argv = [sys.executable, '-B', str(root/'scripts/run_qualification.py'),
                            '--root', str(root), '--output', str(output/'modules'),
                            '--workers', str(workers), '--timeout', str(math.ceil(timeout)),
                            '--platform-supervised']
                report['suite_execution'] = run_process(argv, cwd=root, env=env,
                    log=output/'unittest.log', timeout=timeout)
                if workers > 1 and (output/'modules/report.json').is_file():
                    # Keep both raw locations; no partial runs are merged.
                    suite = json.loads((output/'modules/report.json').read_text(encoding='utf-8'))
                    save_json(output/'unittest.json', suite)
            result_path = output/'unittest.json'
            report['suite'] = json.loads(result_path.read_text(encoding='utf-8')) if result_path.exists() else None
            if result_path.exists(): report['suite_report_sha256'] = digest(result_path.read_bytes())
            report['inputs_unchanged'] = before == manifest(root, evidence=True)
            result = report['suite_execution']
            report['suite_identity_matches'] = suite_identity_matches(report['suite'], identity)
            report['supervision_matches'] = (workers == 1 or
                isinstance(report['suite'], dict) and report['suite'].get('process_group') == result['pid'])
            report['passed'] = (report['inputs_unchanged'] and result['exit_code'] == 0
                                and report['suite_identity_matches'] and report['supervision_matches']
                                and result['outcome'] == 'exited' and suite_passed(report['suite'] or {})
                                and report['workflow']['passed'])
            report['status'] = 'passed' if report['passed'] else result['outcome'] if result['outcome'] != 'exited' else 'failed'
    except KeyboardInterrupt:
        report.update(status='interrupted', passed=False)
    except (OSError, ValueError, KeyError, AssertionError, zipfile.BadZipFile, subprocess.SubprocessError) as error:
        report.update(status='failed', passed=False, message=str(error))
    finally:
        save_json(output/'result.json', report)
    return report


def main(argv=None):
    # A detached launch can inherit an ignored SIGINT; children would inherit it
    # and interrupt/cancellation tests would fail falsely. Restore it first.
    if signal.getsignal(signal.SIGINT) == signal.SIG_IGN:
        signal.signal(signal.SIGINT, signal.default_int_handler)
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('archive', type=Path)
    parser.add_argument('--output', type=Path, required=True, help='new directory for reports; existing paths are refused')
    parser.add_argument('--bash', default='/bin/bash')
    parser.add_argument('--workers', type=int, choices=range(1, 9), default=1,
                        help='1 keeps sequential discovery; 2..8 reuse fresh per-module processes for the full extracted suite')
    parser.add_argument('--timeout', type=float, default=DEFAULT_TIMEOUT,
                        help='seconds for the complete extracted suite (default: six hours)')
    args = parser.parse_args(argv)
    if not 0 < args.timeout < float('inf'): parser.error('--timeout must be positive and finite')
    try:
        report = verify(args.archive, args.output, bash=args.bash, timeout=args.timeout, workers=args.workers)
    except (OSError, ValueError) as error:
        print(f'verify_bundle: {error}', file=sys.stderr)
        return 2
    print(json.dumps({k: v for k, v in report.items() if k not in {'commands', 'workflow', 'suite', 'self_tracker'}}, indent=2))
    return 0 if report['passed'] else 130 if report['status'] == 'interrupted' else 1


if __name__ == '__main__':
    raise SystemExit(main())
