#!/usr/bin/env python3
"""Record the complete 27.05 lifecycle workflow with exact process outcomes and frozen inputs.

Installation-matrix regression tests execute this same scenario in source,
fresh/reused launcher and isolated offline sdist-built-wheel environments. This
entry point keeps a source execution and its disposable projects for inspection.
It is not a substitute for the complete regression suite or gate G27.1.
"""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import platform
import sys
import time
import traceback

from release_support import clean_environment, digest, manifest, save_json

ROOT = Path(__file__).resolve().parents[1]


def qualify(root, output, *, guarded=False):
    root, output = Path(root).resolve(), Path(output).resolve()
    if output == root or root in output.parents and output.relative_to(root).parts[0] not in {'verification', 'build'}:
        raise ValueError('in-tree evidence belongs under verification/ or build/')
    if not hasattr(os, 'getuid') or os.getuid() == 0:
        raise ValueError('run this POSIX/permission qualification as an unprivileged user')
    output.mkdir(parents=True, exist_ok=False)
    frozen = manifest(root)
    save_json(output / 'qualified-inputs.json', frozen)
    sys.path.insert(0, str(root / 'tests'))
    from planning_lifecycle_scenario import run_scenario
    env = dict(clean_environment(python=sys.executable), PYTHONPATH=str(root / 'src'))
    start = time.monotonic()
    stamp = datetime.now(timezone.utc).isoformat()
    try:
        report = run_scenario([sys.executable, '-B', '-m', 'queuetie'], sys.executable,
                              output / 'workflow', env=env, fixtures=root / 'tests', guarded=guarded)
    except BaseException as error:
        report = dict(schema_version=1, passed=False, failure=type(error).__name__, message=str(error),
                      traceback=traceback.format_exc())
    report.update(task='27.05', source_unchanged=manifest(root) == frozen,
                  inputs_sha256=digest(json.dumps(frozen, sort_keys=True).encode()),
                  started_at=stamp, finished_at=datetime.now(timezone.utc).isoformat(),
                  seconds=time.monotonic() - start, uid=os.getuid(),
                  python=platform.python_version(), platform=platform.platform(), machine=platform.machine())
    report['passed'] = report['passed'] and report['source_unchanged']
    trace = output / 'workflow/process-trace.jsonl'
    if trace.exists():
        report['process_trace_sha256'] = digest(trace.read_bytes())
    save_json(output / 'report.json', report)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--output', type=Path, required=True, help='new evidence directory; never resumed or overwritten')
    parser.add_argument('--guarded', action='store_true', help='forbid provider imports/discovery around every CLI entry')
    args = parser.parse_args(argv)
    try:
        report = qualify(args.root, args.output, guarded=args.guarded)
    except (OSError, ValueError) as error:
        print('lifecycle qualification: ' + str(error), file=sys.stderr)
        return 2
    print(json.dumps(dict(passed=report['passed'], commands=len(report.get('commands', [])),
                         phases=len(report.get('phases', [])), seconds=report['seconds'],
                         report=str(args.output / 'report.json')), indent=2))
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
