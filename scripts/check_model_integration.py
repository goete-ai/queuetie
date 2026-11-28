#!/usr/bin/env python3
"""Run the focused G22.1 native-model/five-provider acceptance owners once.

This is developer tooling, not a tracker command. It never transitions tasks or
calls a model service. A report is complete only when every selected test ran and
passed, the real packaging matrix produced evidence, generated views checked,
and the captured source inputs remained unchanged. Skips remain visible failures
of verification; a delivery report may separately explain environmental limits.
"""
from __future__ import annotations

import argparse
from collections import Counter
from contextlib import contextmanager, redirect_stderr, redirect_stdout
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
import traceback
import unittest

from release_support import digest, manifest, outside_source, save_json, temporary_root_policy
from test import run_suite

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'tests')]
from check_provider_corpora import MODULES as CORPUS_MODULES

# Shared owners are deliberately executed once. In particular, 22.01 and 22.04
# use the same real seven-mode installation test, not two independent builds.
MEMBERS = {
    '22.01': ('test_bundles', 'test_first_party_packaging'),
    '22.02': CORPUS_MODULES,
    '22.03': (
        'test_five_provider_lifecycle_integration', 'test_five_provider_concurrency',
        'test_five_provider_qualification', 'test_model_validation',
        'test_model_publication', 'test_model_stale_publication',
        'test_model_lifecycle', 'test_model_units', 'test_model_resolved_inspection',
        'test_model_checks', 'test_snapshots', 'test_catalogue_snapshot',
    ),
    '22.04': ('test_first_party_offline', 'test_first_party_packaging'),
    '22.05': (
        'test_model_work_bounds', 'test_provider_work_bounds',
        'test_provider_worker_bounds', 'test_provider_invocation',
        'test_model_units', 'test_model_inspection', 'test_model_resolved_inspection',
        'test_model_checks', 'test_model_presentation_completion',
        'test_provider_resolution', 'test_provider_results',
        'test_provider_worker_protocol', 'test_provider_worker_limits_integration',
    ),
    '22.06': ('test_docs', 'test_model_documentation'),
}
HARNESS_MODULES = ('test_model_integration_gate',)
MODULES = tuple(dict.fromkeys(name for group in (*MEMBERS.values(), HARNESS_MODULES)
                             for name in group))
FAILURE_COUNTS = ('failures', 'errors', 'skipped', 'expected_failures', 'unexpected_successes')
SCOPE = 'G22.1'
# Active qualification scopes, separated by os.pathsep. The suite includes this
# harness's own tests, so a nested qualify() must never silently start it again.
SCOPE_VARIABLE = 'QUEUETIE_QUALIFICATION_SCOPES'


def active_scopes(environ=None):
    value = (os.environ if environ is None else environ).get(SCOPE_VARIABLE, '')
    return [scope for scope in value.split(os.pathsep) if scope]


def source_identity(files):
    return digest(json.dumps(files, sort_keys=True, ensure_ascii=True,
                             separators=(',', ':'), allow_nan=False).encode('ascii'))


def case_ids(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from case_ids(item)
        else:
            yield item.id()


def load_scope():
    """Capture the actual selected IDs before unittest consumes its suites."""
    loader = unittest.TestLoader()
    suites, expected = [], {}
    for module in MODULES:
        suite = loader.loadTestsFromName(module)
        ids = list(case_ids(suite))
        if not ids or len(ids) != len(set(ids)) or any(
                not name.startswith(module + '.') for name in ids):
            raise ValueError('empty, duplicate or unloadable test owner: ' + module +
                             '\n' + '\n'.join(loader.errors))
        suites.append(suite)
        expected[module] = ids
    return unittest.TestSuite(suites), expected


def summarize_suite(report, expected):
    """Require complete exact case accounting, not an exit code or passed label.

    The input is a fresh run_suite result, never arbitrary imported evidence.
    A failing subtest produces its own record and cannot disappear behind a
    successful enclosing case. Booleans are not accepted as integer counts.
    """
    ids = [name for names in expected.values() for name in names]
    if not ids or len(ids) != len(set(ids)) or any(not names for names in expected.values()):
        raise ValueError('test scope must be nonempty and unique')
    cases = report.get('cases', [])
    if not isinstance(cases, list) or any(not isinstance(row, dict) for row in cases):
        cases = []
    seen = Counter(row.get('id') for row in cases if isinstance(row.get('id'), str))
    passed = {row['id'] for row in cases if row.get('outcome') == 'passed'
              and isinstance(row.get('id'), str) and seen[row['id']] == 1}
    counts = report.get('counts', {})
    if not isinstance(counts, dict):
        counts = {}
    complete = (report.get('passed') is True and report.get('complete') is True
                and all(type(counts.get(key)) is int and counts[key] == 0
                        for key in FAILURE_COUNTS)
                and all(type(counts.get(key)) is int and counts[key] == len(ids)
                        for key in ('tests', 'discovered'))
                and len(cases) == len(ids) and set(seen) == set(ids)
                and passed == set(ids))
    modules = {
        module: dict(test_ids=names, complete=all(name in passed for name in names)
                     and not any(row.get('outcome') != 'passed'
                                 and str(row.get('id', '')).startswith(module + '.')
                                 for row in cases))
        for module, names in expected.items()
    }
    return dict(complete=complete, modules=modules,
                missing=sorted(set(ids) - set(seen)),
                unexpected=sorted(set(seen) - set(ids)),
                duplicates=sorted(name for name, count in seen.items() if count != 1),
                nonpassing=[row for row in cases if row.get('outcome') != 'passed'])


@contextmanager
def qualification_environment(output):
    """Give tests a private HOME and an allowlisted, no-index environment."""
    saved = dict(os.environ)
    # Temporary directories use safe ancestry, not the possibly shared evidence
    # directory. Do not weaken configuration/trust checks or chmod user paths.
    with tempfile.TemporaryDirectory(prefix='queuetie G22.1 ') as temporary:
        work = Path(temporary)
        for name in ('home', 'tmp'):
            (work / name).mkdir(mode=0o700)
        env = {
            'PATH': str(Path(sys.executable).parent) + os.pathsep + os.defpath,
            'HOME': str(work / 'home'), 'TMPDIR': str(work / 'tmp'),
            'XDG_CONFIG_HOME': str(work / 'home/config'),
            'XDG_STATE_HOME': str(work / 'home/state'), 'LANG': 'C.UTF-8',
            'PIP_NO_INDEX': '1', 'PIP_CONFIG_FILE': os.devnull,
            'PIP_DISABLE_PIP_VERSION_CHECK': '1', 'PYTHONDONTWRITEBYTECODE': '1',
            'PYTHONNOUSERSITE': '1', 'GIT_CONFIG_NOSYSTEM': '1',
            'GIT_CONFIG_GLOBAL': os.devnull, 'QUEUETIE_PYTHON': sys.executable,
            'PYTHONPATH': str(ROOT / 'src') + os.pathsep + str(ROOT / 'tests'),
            'QUEUETIE_PACKAGING_EVIDENCE': str(output / 'packaging.json'),
            SCOPE_VARIABLE: os.pathsep.join(dict.fromkeys([*active_scopes(saved), SCOPE])),
        }
        os.environ.clear()
        os.environ.update(env)
        try:
            yield env
        finally:
            os.environ.clear()
            os.environ.update(saved)


def same_interpreter(reported):
    """Return how the child's reported executable matches this interpreter.

    Some interpreters report one binary through different paths: Homebrew's own
    sitecustomize rewrites sys.executable to its opt path, and the probe hook
    shadows it, so the child reports the Cellar path. Identity is the file, not
    the spelling: 'exact', 'same_file' (os.path.samefile, so symlinks and hard
    links resolve to one device and inode) or None when it is another file.
    """
    if not isinstance(reported, str) or not reported:
        return None
    if reported == sys.executable:
        return 'exact'
    if not os.path.isabs(reported):
        return None
    try:
        return 'same_file' if os.path.samefile(reported, sys.executable) else None
    except (OSError, ValueError):
        return None


def startup_check(output, env):
    """Fail early when global interpreter hooks shadow the real test guards.

    The lifecycle, concurrency and bounded-work owners deliberately require
    startup receipts from their actual CLI children. A global .pth file can
    reorder sys.path ahead of PYTHONPATH and silently load another sitecustomize.
    Do not remove that hook or weaken the owners: require a clean interpreter.
    This probe is an environment precondition, not product/offline evidence.
    """
    with tempfile.TemporaryDirectory(prefix='queuetie G22.1 startup ') as temporary:
        hook = Path(temporary) / 'sitecustomize.py'
        hook.write_text('import sys\nsys._queuetie_g22_probe = ' + repr(str(hook)) + '\n',
                        encoding='utf-8')
        child_env = dict(env)
        prior = child_env.get('PYTHONPATH')
        child_env['PYTHONPATH'] = temporary + (os.pathsep + prior if prior else '')
        code = ('import json, os, sys; '
                'print(json.dumps(dict(pid=os.getpid(), executable=sys.executable, '
                'hook=getattr(sys.modules.get("sitecustomize"), "__file__", None), '
                'probe=getattr(sys, "_queuetie_g22_probe", None))))')
        argv = [sys.executable, '-B', '-c', code]
        completed = subprocess.run(argv, cwd=ROOT, env=child_env, capture_output=True,
                                   text=True, timeout=30)
        (output / 'startup.stdout').write_text(completed.stdout, encoding='utf-8')
        (output / 'startup.stderr').write_text(completed.stderr, encoding='utf-8')
        try:
            data = json.loads(completed.stdout)
        except (ValueError, TypeError):
            data = None
        match = same_interpreter(data.get('executable')) if isinstance(data, dict) else None
        passed = (completed.returncode == 0 and isinstance(data, dict)
                  and type(data.get('pid')) is int and data['pid'] > 0
                  and match is not None
                  and data.get('hook') == str(hook) and data.get('probe') == str(hook))
        return dict(argv=argv, cwd='.', exit_status=completed.returncode, passed=passed,
                    expected_hook=str(hook), expected_executable=sys.executable,
                    executable_match=match, stdout='startup.stdout', stderr='startup.stderr',
                    data=data)


def generated_check(output, env):
    argv = [sys.executable, '-B', '-m', 'queuetie', '--root', str(ROOT),
            'check', '--generated']
    completed = subprocess.run(argv, cwd=ROOT, env=env, capture_output=True,
                               text=True, timeout=120)
    (output / 'generated.stdout').write_text(completed.stdout, encoding='utf-8')
    (output / 'generated.stderr').write_text(completed.stderr, encoding='utf-8')
    try:
        data = json.loads(completed.stdout)
    except (ValueError, TypeError):
        data = None
    return dict(argv=argv, cwd='.', exit_status=completed.returncode,
                passed=completed.returncode == 0 and isinstance(data, dict)
                and data.get('result') == 'ok', stdout='generated.stdout',
                stderr='generated.stderr', data=data)


def qualify(output):
    if SCOPE in active_scopes():
        raise RuntimeError(SCOPE + ' qualification is already running in this environment; '
                           'refusing to start a nested run of the same scope')
    output = outside_source(ROOT, output)
    output.mkdir(parents=True, exist_ok=False, mode=0o700)
    report = dict(schema_version=1, task='G22.1', passed=False, complete=False,
                  status='running', modules=list(MODULES),
                  started_at=datetime.now(timezone.utc).isoformat(),
                  environment=dict(executable=sys.executable, python=platform.python_version(),
                                   system=platform.system(), machine=platform.machine(),
                                   temporary_root=temporary_root_policy()),
                  live_service_verified=False, other_gates_closed=False)
    path = output / 'report.json'
    save_json(path, report)
    try:
        before = manifest(ROOT)
        save_json(output / 'source-manifest.json', before)
        report.update(source_manifest_sha256=source_identity(before), source_files=len(before))
        save_json(path, report)
        with qualification_environment(output) as env:
            # Children receive this private TMPDIR, not the caller's.
            report['environment']['child_temporary_root'] = temporary_root_policy(env)
            report['startup'] = startup_check(output, env)
            save_json(path, report)
            if not report['startup']['passed']:
                raise ValueError('interpreter startup hooks shadow the test guards; use a clean '
                                 'virtual environment without global startup overrides and with '
                                 'the local build backend available (see startup.stdout)')
            suite, expected = load_scope()
            save_json(output / 'test-inventory.json', expected)
            with (output / 'tests.log').open('w', encoding='utf-8') as stream:
                with redirect_stdout(stream), redirect_stderr(stream):
                    tests = run_suite(suite, stream=stream)
            tests['modules'] = list(MODULES)
            save_json(output / 'tests.json', tests)
            coverage = summarize_suite(tests, expected)
            report.update(tests='tests.json', test_log='tests.log', counts=tests['counts'],
                          coverage=coverage,
                          members={member: dict(modules=list(modules),
                              complete=all(coverage['modules'][name]['complete'] for name in modules))
                              for member, modules in MEMBERS.items()})
            # Even failed assertions must not prevent this independent required
            # read-only check. Neither sync nor any task transition is invoked.
            report['generated'] = generated_check(output, env)
            packaging_path = output / 'packaging.json'
            packaging = json.loads(packaging_path.read_text(encoding='utf-8')) if packaging_path.exists() else {}
            report['packaging'] = dict(report='packaging.json',
                complete=packaging.get('passed') is True
                and packaging.get('source_inputs_unchanged') is True)
        report['source_unchanged'] = manifest(ROOT) == before
        complete = (coverage['complete'] and report['generated']['passed']
                    and report['packaging']['complete'] and report['source_unchanged'])
        report.update(passed=complete, complete=complete,
                      status='passed' if complete else 'failed')
    except BaseException as error:
        report.update(status='failed', passed=False, complete=False,
                      error=str(error), traceback=traceback.format_exc())
        raise
    finally:
        report['finished_at'] = datetime.now(timezone.utc).isoformat()
        save_json(path, report)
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
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        print(f'model integration qualification failed: {error}', file=sys.stderr)
        return 1
    print(json.dumps({key: report[key] for key in
                     ('task', 'passed', 'complete', 'counts', 'source_manifest_sha256',
                      'source_unchanged', 'members')}, indent=2, ensure_ascii=True))
    return 0 if report['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
