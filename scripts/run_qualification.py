#!/usr/bin/env python3
"""Capture every discovered test in fresh per-module processes and bind its inputs.

No prior run is resumed or merged. Reports include all cases, failures, process
outcomes and log identities. The independent foundation and sequence acceptance
checkers consume the same directory. Run under an unprivileged POSIX user.
"""
from __future__ import annotations
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import platform
import sys
import threading
import time
import unittest

from check_planning_foundations import discover_tests
from release_support import clean_environment, manifest, run_process, save_json
from test import run_suite

ROOT = Path(__file__).resolve().parents[1]


def now():
    return datetime.now(timezone.utc).isoformat()


def run_module(root, directory, module):
    """Internal subprocess entry; execute only the frozen module's exact cases."""
    plan = json.loads((directory / 'plan.json').read_text(encoding='utf-8'))
    identifiers = [name for name in plan['expected'] if name.split('.')[0] == module]
    if not identifiers:
        raise ValueError('module has no frozen cases: ' + module)
    path = directory / (module + '.json')
    if path.exists():
        raise ValueError('refusing to replace module evidence: ' + str(path))
    sys.path[:0] = [str(root / 'src'), str(root / 'tests')]
    suite = unittest.TestLoader().loadTestsFromNames(identifiers)
    report = run_suite(suite, capture_interrupt=True)
    report['module'] = module
    report['uid'] = os.getuid() if hasattr(os, 'getuid') else None
    report['process_group'] = os.getpgrp()
    save_json(path, report)
    return 130 if report.get('interrupted') else 0 if report['complete'] else 1


def qualify(root, directory, *, workers=2, timeout=1200, platform_supervised=False):
    if platform_supervised and os.getpgrp() != os.getpid():
        raise ValueError('platform supervision requires a dedicated owning process group')
    root, directory = Path(root).resolve(), Path(directory).resolve()
    if directory == root or root in directory.parents and directory.relative_to(root).parts[0] not in {'verification', 'build'}:
        raise ValueError('in-tree results belong under verification/ or build/')
    if workers < 1 or workers > 8 or timeout <= 0:
        raise ValueError('workers must be 1..8 and timeout must be positive')
    directory.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    stamp = now()
    qualified = manifest(root)
    inventory = discover_tests(root)
    expected = sorted(inventory)
    grouped = Counter(name.split('.')[0] for name in expected)
    modules = sorted(grouped)
    save_json(directory / 'qualified-inputs.json', qualified)
    save_json(directory / 'plan.json', dict(expected=expected, modules=modules, counts=dict(grouped),
                                           origins=inventory))
    environment = clean_environment(python=sys.executable)
    environment['PYTHONPATH'] = os.pathsep.join(str(root / name) for name in ('src', 'tests'))
    reports, receipts, issues, timings = {}, {}, [], {}
    save_json(directory / 'progress.json', dict(started_at=stamp, completed=0,
              total_modules=len(modules), discovered=len(expected), running=True))

    running, lock = {}, threading.Lock()

    def snapshot_running():
        with lock:
            return dict(running)

    def execute(module):
        with lock:
            running[module] = now()
        receipt = run_process([sys.executable, '-B', root / 'scripts/run_qualification.py',
                               '--root', root, '--output', directory, '--module', module],
                              cwd=root, env=environment, log=directory / (module + '.log'),
                              timeout=None if platform_supervised else timeout,
                              supervised=platform_supervised)
        receipt.update(module=module, report=module + '.json',
                       report_present=(directory / (module + '.json')).is_file())
        save_json(directory / (module + '-process.json'), receipt)
        with lock:
            running.pop(module, None)
        return receipt

    # The parent is not a detached service: it blocks until all workers exit.
    # Standalone workers bound their own groups. Under verify_platform they
    # instead share the outer supervisor's group so whole-row cancellation also
    # terminates modules and their non-detached children, not just this recorder.
    with ThreadPoolExecutor(max_workers=workers) as executor:
        futures = {executor.submit(execute, name): name for name in modules}
        for future in as_completed(futures):
            module = futures[future]
            receipt = future.result()
            receipts[module] = receipt
            if receipt['report_present']:
                try:
                    reports[module] = json.loads((directory / receipt['report']).read_text(encoding='utf-8'))
                except (OSError, ValueError) as error:
                    issues.append(f'{module}: unreadable report: {error}')
            result = reports.get(module, {})
            if receipt['exit_code'] != 0 or receipt['outcome'] != 'exited' or not result.get('complete'):
                issues.append(f'{module}: process or suite did not complete successfully')
            seconds = result.get('seconds')
            timings[module] = None if seconds is None else round(seconds, 3)
            print(f"{len(receipts)}/{len(modules)} {module}: "
                  f"{result.get('counts', {}).get('tests', 0)} cases, exit {receipt['exit_code']}"
                  + ('' if seconds is None else f', {seconds:.1f}s'), flush=True)
            # Incremental and readable mid-run: a stalled module stays listed with
            # its start time instead of waiting for the final report.
            save_json(directory / 'progress.json', dict(started_at=stamp, completed=len(receipts),
                      total_modules=len(modules), discovered=len(expected), issues=issues,
                      running=len(receipts) != len(modules), running_modules=snapshot_running(),
                      elapsed_seconds=round(time.monotonic() - started, 1), module_seconds=dict(timings)))
    cases = [case for module in modules for case in reports.get(module, {}).get('cases', [])]
    exact = Counter(case.get('id') for case in cases) == Counter(expected)
    count_keys = ('tests', 'discovered', 'failures', 'errors', 'skipped',
                  'expected_failures', 'unexpected_successes')
    counts = {key: sum(reports.get(module, {}).get('counts', {}).get(key, 0) for module in modules)
              for key in count_keys}
    unchanged = qualified == manifest(root)
    passed = (not issues and exact and unchanged and counts['tests'] == counts['discovered'] == len(expected)
              and all(counts[key] == 0 for key in count_keys[2:])
              and all(case.get('outcome') == 'passed' for case in cases))
    report = dict(schema_version=1, passed=passed, complete=passed, interrupted=False,
                  pattern='test*.py',
                  source_unchanged=unchanged, exact_case_accounting=exact, counts=counts,
                  cases=cases, runs=[receipts[module] for module in modules], issues=issues,
                  python=platform.python_version(), system=platform.system(), machine=platform.machine(),
                  platform=platform.platform(), executable=sys.executable,
                  uid=os.getuid() if hasattr(os, 'getuid') else None,
                  started_at=stamp, finished_at=now(), seconds=time.monotonic() - started,
                  workers=workers, module_timeout=None if platform_supervised else timeout,
                  module_seconds=timings,
                  platform_supervised=platform_supervised, process_group=os.getpgrp())
    save_json(directory / 'report.json', report)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--output', type=Path, required=True, help='fresh evidence directory')
    parser.add_argument('--workers', type=int, default=2)
    parser.add_argument('--timeout', type=int, default=1200, help='seconds per module process group')
    parser.add_argument('--module', help=argparse.SUPPRESS)
    parser.add_argument('--platform-supervised', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    try:
        if args.module:
            return run_module(args.root.resolve(), args.output.resolve(), args.module)
        result = qualify(args.root, args.output, workers=args.workers, timeout=args.timeout,
                         platform_supervised=args.platform_supervised)
        print(json.dumps({key: result[key] for key in ('passed', 'counts', 'seconds', 'issues')}, indent=2))
        return 0 if result['passed'] else 1
    except (OSError, ValueError) as error:
        print('qualification failed: ' + str(error), file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
