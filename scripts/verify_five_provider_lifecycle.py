#!/usr/bin/env python3
"""Qualify task 22.03 through one source CLI lifecycle and concurrency run.

All provider substitutions and tracker mutations belong to a disposable source
copy. Reports contain actual commands and assertions, not model execution claims.
Installation/platform qualification remains with its separate task owners.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import platform
import shutil
import sys
import tempfile
import traceback

from release_support import copy_sources, digest, manifest, outside_source, save_json, temporary_root_policy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))

from five_provider_lifecycle_scenario import (
    run_scenario as run_lifecycle, scenario_passed as lifecycle_passed,
)
from five_provider_concurrency_scenario import (
    run_scenario as run_concurrency, scenario_passed as concurrency_passed,
)
from model_cli_workflow_support import offline_environment


def source_identity(files):
    return digest(json.dumps(files, sort_keys=True, ensure_ascii=True,
                             separators=(',', ':')).encode('ascii'))


def qualify(output):
    """Run both phases against the same captured source, preserving failures."""
    output = outside_source(ROOT, output)
    output.mkdir(parents=True, exist_ok=False, mode=0o700)
    report = dict(schema_version=1, task='22.03', status='running', passed=False,
                  mode='source', phases=[],
                  started_at=datetime.now(timezone.utc).isoformat(),
                  environment=dict(python=platform.python_version(),
                                   executable=sys.executable,
                                   system=platform.system(),
                                   machine=platform.machine(),
                                   temporary_root=temporary_root_policy()))
    report_path = output / 'report.json'
    save_json(report_path, report)
    work = None
    try:
        before = manifest(ROOT)
        # HOME and XDG fixtures need safe ancestry; the output location itself
        # may be a world-writable shared workspace. Never chmod that workspace
        # or relax production configuration/trust checks to accommodate it.
        work = Path(tempfile.mkdtemp(prefix='queuetie five-provider lifecycle '))
        source = work / 'source'
        copied = copy_sources(ROOT, source)
        if copied != before:
            raise ValueError('source changed before qualification')
        save_json(output / 'source-manifest.json', before)
        report.update(source_manifest_sha256=source_identity(before),
                      source_files=len(before), source_directory=str(source),
                      package_directory=str(source / 'src/queuetie'))
        env = offline_environment(os.environ)
        env['PYTHONPATH'] = str(source / 'src')
        command = [sys.executable, '-B', '-m', 'queuetie']
        report['command'] = command
        save_json(report_path, report)

        lifecycle = run_lifecycle(
            command, work / 'lifecycle', package_directory=source / 'src/queuetie',
            fixture_root=source, env=env, python=sys.executable,
            startup_directory=source / 'src', report_path=output / 'lifecycle.json')
        if not lifecycle_passed(lifecycle):
            raise ValueError('incomplete or failed five-provider lifecycle coverage')
        report['phases'].append(dict(name='lifecycle', passed=True,
                                     report='lifecycle.json'))
        save_json(report_path, report)

        concurrency = run_concurrency(
            command, work / 'concurrency', package_directory=source / 'src/queuetie',
            fixture_root=source, env=env, startup_directory=source / 'src',
            report_path=output / 'concurrency.json')
        if not concurrency_passed(concurrency):
            raise ValueError('incomplete or failed five-provider concurrency coverage')
        report['phases'].append(dict(name='concurrency', passed=True,
                                     report='concurrency.json'))
        if manifest(source) != before or manifest(ROOT) != before:
            raise ValueError('qualification changed source inputs')
        shutil.rmtree(work)
        report.update(status='passed', passed=True, source_unchanged=True,
                      disposable_source_restored=True)
    except BaseException as error:
        report.update(status='failed', passed=False, error=str(error),
                      traceback=traceback.format_exc(),
                      work_directory=None if work is None else str(work))
        raise
    finally:
        report['finished_at'] = datetime.now(timezone.utc).isoformat()
        save_json(report_path, report)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--output', type=Path, required=True,
                        help='new evidence directory outside the source tree')
    args = parser.parse_args(argv)
    try:
        report = qualify(args.output)
    except KeyboardInterrupt:
        return 130
    except (OSError, ValueError, RuntimeError) as error:
        print(f'five-provider lifecycle qualification failed: {error}', file=sys.stderr)
        return 1
    print(json.dumps(report, indent=2, ensure_ascii=True))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
