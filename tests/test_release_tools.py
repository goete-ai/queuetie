"""Release evidence must distinguish execution, skips, setup failures, and source drift."""
from __future__ import annotations

from contextlib import redirect_stderr, redirect_stdout
import importlib.util
from importlib import metadata
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import release_support as support
import verify_platform as platform_runner

spec = importlib.util.spec_from_file_location('queuetie_test_runner', ROOT / 'scripts/test.py')
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


# Harness fixture rows run a tiny copied suite and build no package, so they
# replace only the setuptools/wheel probe. Without this, every routine run on an
# interpreter lacking requirements-dev.txt (CPython 3.12+ venvs, Homebrew)
# stopped at setup_error before reaching the behavior under test (44.11).
# test_real_row_without_build_dependencies_is_a_setup_error keeps the real probe covered.
def fixture_build_dependencies(identity):
    identity['build_dependencies'] = {}
    return []


def fixture_verify_platform(text):
    guard = "\nif __name__ == '__main__':"
    assert text.count(guard) == 1, 'verify_platform.py main guard moved'
    override = ('\ndef build_dependency_problems(identity):  # harness fixture: builds no package\n'
                "    identity['build_dependencies'] = {}\n    return []\n\n")
    return text.replace(guard, override + guard)


class OutcomeTests(unittest.TestCase):
    def sample(self, method, *, decorate=lambda x: x):
        case = type('ExampleCase', (unittest.TestCase,), {'test_case': decorate(method)})
        result = runner.run_suite(unittest.defaultTestLoader.loadTestsFromTestCase(case),
                                  stream=io.StringIO(), verbosity=0)
        result['pattern'] = 'test*.py'
        return result

    def test_success_records_exact_count_and_case(self):
        report = self.sample(lambda test: test.assertTrue(True))
        self.assertTrue(platform_runner.suite_passed(report))
        self.assertEqual(report['counts']['discovered'], 1)
        self.assertEqual(report['counts']['tests'], 1)
        self.assertEqual(report['cases'][0]['outcome'], 'passed')

    def test_empty_discovery_is_not_a_release_pass(self):
        report = runner.run_suite(unittest.TestSuite(), stream=io.StringIO())
        self.assertFalse(report['passed'])
        self.assertFalse(platform_runner.suite_passed(report))

    def test_failures_and_errors_have_distinct_outcomes(self):
        def fail(test): test.fail('failed assertion')
        def error(test): raise ValueError('unexpected exception')
        for method, kind, key in [(fail, 'failed', 'failures'), (error, 'error', 'errors')]:
            with self.subTest(kind=kind):
                result = self.sample(method)
                self.assertEqual(result['counts'][key], 1)
                self.assertEqual(result['cases'][0]['outcome'], kind)
                self.assertFalse(platform_runner.suite_passed(result))

    def test_skip_and_expected_failure_are_incomplete_not_release_success(self):
        result = self.sample(lambda test: None, decorate=unittest.skip('actual prerequisite unavailable'))
        self.assertTrue(result['passed'])
        self.assertFalse(result['complete'])
        self.assertEqual(result['cases'][0]['detail'], 'actual prerequisite unavailable')
        self.assertFalse(platform_runner.suite_passed(result))
        result = self.sample(lambda test: test.fail('known problem'), decorate=unittest.expectedFailure)
        self.assertEqual(result['counts']['expected_failures'], 1)
        self.assertFalse(platform_runner.suite_passed(result))

    def test_unexpected_success_is_not_silently_accepted(self):
        result = self.sample(lambda test: None, decorate=unittest.expectedFailure)
        self.assertEqual(result['counts']['unexpected_successes'], 1)
        self.assertFalse(result['passed'])

    def test_subtest_failure_retains_the_parameter_and_failure(self):
        def method(test):
            for value in [1, 2]:
                with test.subTest(value=value): test.assertEqual(value, 1)
        result = self.sample(method)
        self.assertEqual(result['counts']['tests'], 1)
        self.assertEqual(result['counts']['failures'], 1)
        self.assertIn('value=2', result['cases'][0]['id'])
        self.assertFalse(result['passed'])

    def test_rejects_partial_and_inconsistent_reports(self):
        good = self.sample(lambda test: None)
        for patch in [{'counts': {}}, {'pattern': 'test_one.py'}, {'complete': False}, {'schema_version': 9}]:
            self.assertFalse(platform_runner.suite_passed({**good, **patch}))
        counts = {**good['counts'], 'discovered': 2}
        self.assertFalse(platform_runner.suite_passed({**good, 'counts': counts}))

    def test_malformed_report_shapes_fail_closed(self):
        good = self.sample(lambda test: None)
        for value in (None, [], 1, 'not a report', True):
            with self.subTest(value=value):
                self.assertFalse(platform_runner.suite_passed(value))
                self.assertFalse(platform_runner.suite_passed({**good, 'counts': value}))
        for patch in ({'schema_version': True},
                      {'counts': {**good['counts'], 'discovered': True}}):
            self.assertFalse(platform_runner.suite_passed({**good, **patch}))

    def test_case_receipts_cannot_be_omitted_duplicated_or_contradict_counts(self):
        good = self.sample(lambda test: None)
        for cases in (None, {}, [], [None], [True], ['passed'],
                      [{'id': '', 'outcome': 'passed'}],
                      [{'id': [], 'outcome': 'passed'}],
                      [{'id': 'test.example', 'outcome': 'skipped'}],
                      [{'id': 'test.example', 'outcome': 'failed'}],
                      [{'id': 'test.example', 'outcome': 'error'}],
                      [{'id': 'test.example', 'outcome': 'expected_failure'}],
                      [{'id': 'test.example', 'outcome': 'unexpected_success'}],
                      [{'id': 'test.example', 'outcome': True}],
                      [{**good['cases'][0]}, {**good['cases'][0]}]):
            with self.subTest(cases=cases):
                self.assertFalse(platform_runner.suite_passed({**good, 'cases': cases}))
        duplicate = {**good, 'cases': [good['cases'][0], good['cases'][0]],
                     'counts': {**good['counts'], 'tests': 2, 'discovered': 2}}
        self.assertFalse(platform_runner.suite_passed(duplicate))
        self.assertFalse(platform_runner.suite_passed({**good, 'interrupted': True}))
        self.assertFalse(platform_runner.suite_passed({**good, 'interrupted': 'false'}))

    def test_suite_runtime_identity_cannot_be_inherited_from_another_row(self):
        identity = dict(python='3.13.5', executable='/chosen/python',
                        system='Linux', machine='x86_64', platform='Linux-test')
        self.assertTrue(platform_runner.suite_identity_matches(dict(identity), identity))
        for key in identity:
            with self.subTest(key=key):
                self.assertFalse(platform_runner.suite_identity_matches({**identity, key: 'other'}, identity))
                self.assertFalse(platform_runner.suite_identity_matches({**identity, key: None}, identity))
                self.assertFalse(platform_runner.suite_identity_matches({}, {key: None}))
        for value in (None, [], True, 'report'):
            self.assertFalse(platform_runner.suite_identity_matches(value, identity))
            self.assertFalse(platform_runner.suite_identity_matches(identity, value))
        self.assertFalse(platform_runner.suite_identity_matches({}, {}))

    def test_importing_runner_does_not_discover_or_execute_tests(self):
        with mock.patch.object(unittest.defaultTestLoader, 'discover', side_effect=AssertionError('recursive discovery')):
            spec.loader.exec_module(importlib.util.module_from_spec(spec))

    def test_report_does_not_overwrite_previous_evidence_or_source(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'result.json'
            path.write_text('previous')
            with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                runner.main(['--json-report', str(path)])
            self.assertEqual(path.read_text(), 'previous')
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            runner.main(['--json-report', str(ROOT / 'scripts/new.json')])
        self.assertFalse((ROOT / 'scripts/new.json').exists())


class PlatformRunnerTests(unittest.TestCase):
    def test_expected_runtime_and_os_are_not_labels_that_can_be_faked(self):
        identity, problems = platform_runner.preflight(bash='/bin/bash', expect_python='0.0', expect_system='NeverOS')
        self.assertEqual(identity['python'], '.'.join(map(str, sys.version_info[:3])))
        self.assertTrue(any('Expected Python' in x for x in problems))
        self.assertTrue(any('Expected system' in x for x in problems))

    def test_missing_shell_and_build_module_are_setup_errors(self):
        original = importlib.util.find_spec
        with mock.patch.object(importlib.util, 'find_spec', side_effect=lambda n: None if n == 'wheel' else original(n)):
            _, problems = platform_runner.preflight(bash='/queuetie/missing/bash')
        self.assertTrue(any('wheel' in x for x in problems))
        self.assertTrue(any('Missing executable: bash' in x for x in problems))

    def test_build_probe_is_skipped_only_when_the_caller_builds_nothing(self):
        # 44.14: source/wrapper model CLI runs pass build_dependencies=False.
        missing = ['Missing prerequisite module: setuptools. See requirements-dev.txt and docs/PLATFORMS.md.']
        def probe(identity):
            identity['build_dependencies'] = {}
            return list(missing)
        with mock.patch.object(platform_runner, 'build_dependency_problems', side_effect=probe) as called:
            real_identity, real_problems = platform_runner.preflight(bash='/bin/bash')
            called.assert_called_once()
            called.reset_mock()
            identity, problems = platform_runner.preflight(bash='/bin/bash', build_dependencies=False)
            called.assert_not_called()
        self.assertLessEqual(set(missing), set(real_problems))
        self.assertNotIn('build_dependencies_required', real_identity)
        self.assertFalse(set(missing) & set(problems))
        self.assertIs(identity['build_dependencies_required'], False)
        self.assertNotIn('build_dependencies', identity)

    def test_setup_error_persists_report_without_starting_tests(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / 'report'
            with mock.patch.object(platform_runner, 'run_process', side_effect=AssertionError('must not run')):
                result = platform_runner.verify(target, expect_python='0.0')
            self.assertEqual(result['status'], 'setup_error')
            self.assertFalse(result['passed'])
            self.assertFalse((target / 'unittest.log').exists())
            self.assertEqual(json.loads((target / 'result.json').read_text())['status'], 'setup_error')

    def test_existing_and_unsafe_output_paths_are_refused(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(FileExistsError): platform_runner.verify(Path(directory))
        with self.assertRaises(ValueError): platform_runner.verify(ROOT / 'src/reports')
        self.assertFalse((ROOT / 'src/reports').exists())

    def test_selected_bash_covers_child_shebangs_and_preserves_parent_environment(self):
        with tempfile.TemporaryDirectory(prefix='selected shell with spaces ') as directory:
            root = Path(directory)
            spy = root / 'bash-proxy'
            marker = root / 'called'
            spy.write_text('#!/bin/sh\nprintf yes >> "' + str(marker) + '"\nexec /bin/bash "$@"\n')
            spy.chmod(0o755)
            script = root / 'wrapper'
            script.write_text('#!/usr/bin/env bash\nprintf "%s" "$BASH_VERSION"\n')
            script.chmod(0o755)
            before = dict(os.environ)
            with support.selected_bash(spy, python=sys.executable) as env:
                self.assertEqual(env['QUEUETIE_PYTHON'], sys.executable)
                # Both scripts are new executables, each assessed on first run.
                value = subprocess.run([str(script)], env=env, text=True, capture_output=True,
                                       timeout=support.first_executions_timeout(2))
            self.assertEqual(value.returncode, 0)
            self.assertTrue(marker.exists())
            self.assertTrue(value.stdout)
            self.assertEqual(before, dict(os.environ))

    def test_timeout_is_explicit_and_partial_log_is_retained(self):
        with tempfile.TemporaryDirectory() as directory:
            log = Path(directory) / 'run.log'
            result = support.run_process([sys.executable, '-c', 'import time; print("started",flush=True); time.sleep(20)'],
                                         cwd=directory, env=support.clean_environment(), log=log, timeout=0.5)
            self.assertEqual(result['outcome'], 'timeout')
            self.assertEqual(result['exit_code'], 124)
            self.assertIn('started', log.read_text())
            self.assertEqual(result['log_sha256'], support.digest(log.read_bytes()))

    def test_interruption_kills_process_group_and_is_not_passed(self):
        with tempfile.TemporaryDirectory() as directory:
            process = mock.Mock(pid=12345)
            process.wait.side_effect = [KeyboardInterrupt, -9]
            with mock.patch.object(subprocess, 'Popen', return_value=process), mock.patch.object(os, 'killpg') as kill:
                result = support.run_process(['unused'], cwd=directory, env={}, log=Path(directory)/'run.log')
            self.assertEqual(result['outcome'], 'interrupted')
            self.assertEqual(result['exit_code'], 130)
            kill.assert_called_once()

    def test_real_row_without_build_dependencies_is_a_setup_error(self):
        # The fixture rows below replace this probe; a real row still refuses
        # to run, and claims no pass, without the requirements-dev.txt backend.
        real_find = importlib.util.find_spec
        hidden = lambda name, *a, **k: None if name in ('setuptools', 'wheel') else real_find(name, *a, **k)
        present = lambda name, *a, **k: object() if name in ('setuptools', 'wheel') else real_find(name, *a, **k)
        def missing(name):
            raise metadata.PackageNotFoundError(name)
        old = {'setuptools': '67.8.0', 'wheel': '0.45.1'}.__getitem__
        cases = (('missing', hidden, missing, [
                     *(f'Missing prerequisite module: {n}. See requirements-dev.txt and docs/PLATFORMS.md.'
                       for n in ('setuptools', 'wheel')),
                     *(f'Cannot verify build dependency version: {n}.' for n in ('setuptools', 'wheel'))], {}),
                 ('old', present, old, ['The build backend requires setuptools >= 68.'],
                  {'setuptools': '67.8.0', 'wheel': '0.45.1'}))
        for label, find_spec, version, problems, recorded in cases:
            with self.subTest(label), tempfile.TemporaryDirectory() as directory, \
                    mock.patch.object(importlib.util, 'find_spec', find_spec), \
                    mock.patch.object(metadata, 'version', version), \
                    mock.patch.dict(sys.modules, {'setuptools': None} if label == 'missing' else {}):
                identity = {}
                self.assertEqual(platform_runner.build_dependency_problems(identity), problems)
                self.assertEqual(identity['build_dependencies'], recorded)
                report = platform_runner.verify(Path(directory) / 'evidence', root=ROOT)
            self.assertEqual((report['status'], report['passed']), ('setup_error', False))
            self.assertLessEqual(set(problems), set(report['setup_errors']))
            self.assertNotIn('suite_report_sha256', report)

    def real_row(self, *, mutate_report='', skip=False, workers=1, fail=False):
        """Execute a tiny isolated harness fixture, never label it product evidence."""
        temporary = tempfile.TemporaryDirectory(prefix='platform harness fixture ')
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name) / 'fixture source'
        (root / 'scripts').mkdir(parents=True)
        (root / 'tests').mkdir()
        text = (ROOT / 'scripts/test.py').read_text()
        if mutate_report:
            text = text.replace("        report['pattern'] = args.pattern",
                                "        report['pattern'] = args.pattern\n        " + mutate_report)
        (root / 'scripts/test.py').write_text(text)
        (root / 'tests/test_example.py').write_text(
            'import unittest\nclass Example(unittest.TestCase):\n'
            + ("    @unittest.skip('fixture prerequisite unavailable')\n" if skip else '')
            + '    def test_example(self):\n        self.assertEqual(2 + 2, 4)\n')
        if fail:
            (root / 'tests/test_example.py').write_text(
                'import unittest\nclass Example(unittest.TestCase):\n'
                '    def test_example(self):\n        self.fail("fixture failure")\n')
        if workers > 1:
            for name in ('run_qualification.py', 'release_support.py', 'check_planning_foundations.py'):
                (root / 'scripts' / name).write_bytes((ROOT / 'scripts' / name).read_bytes())
            (root / 'tests/test_second.py').write_bytes((root / 'tests/test_example.py').read_bytes())
        before = support.manifest(root)
        output = Path(temporary.name) / 'evidence'
        with mock.patch.object(platform_runner, 'build_dependency_problems', fixture_build_dependencies):
            report = platform_runner.verify(output, root=root, timeout=30, workers=workers)
        self.assertEqual(before, support.manifest(root))
        self.assertEqual(report, json.loads((output / 'result.json').read_text()))
        self.assertEqual(report['suite_report_sha256'], support.digest((output / 'unittest.json').read_bytes()))
        self.assertEqual(report['execution']['log_sha256'], support.digest((output / 'unittest.log').read_bytes()))
        self.assertEqual(report['execution']['exit_code'], 1 if fail or skip and workers > 1 else 0)
        self.assertEqual(report['execution']['outcome'], 'exited')
        self.assertTrue(report['source_inputs_unchanged'])
        self.assertTrue(report['copied_inputs_unchanged'])
        return report

    def test_real_fixture_row_requires_matching_runtime_and_complete_case_receipts(self):
        report = self.real_row()
        self.assertTrue(report['passed'])
        self.assertEqual(report['status'], 'passed')
        self.assertTrue(report['suite_identity_matches'])
        self.assertEqual(report['environment']['uid'], os.getuid())
        self.assertEqual(report['environment']['euid'], os.geteuid())
        self.assertEqual(report['suite']['counts']['tests'], 1)
        # 35.03 migration: rows keep id/outcome and add non-negative timings.
        self.assertEqual([{k: c[k] for k in ('id', 'outcome')} for c in report['suite']['cases']],
                         [{'id': 'test_example.Example.test_example', 'outcome': 'passed'}])
        case, = report['suite']['cases']
        self.assertEqual(set(case), {'id', 'outcome', 'seconds', 'setup_seconds'})
        self.assertTrue(all(case[key] >= 0 for key in ('seconds', 'setup_seconds')))

    def test_real_fixture_row_rejects_another_runtime_despite_successful_exit(self):
        report = self.real_row(mutate_report="report['python'] = '0.0.0'")
        self.assertFalse(report['passed'])
        self.assertEqual(report['status'], 'failed')
        self.assertFalse(report['suite_identity_matches'])
        self.assertTrue(platform_runner.suite_passed(report['suite']))

    def test_real_fixture_row_rejects_truncated_cases_despite_successful_counts(self):
        report = self.real_row(mutate_report="report['cases'] = []")
        self.assertFalse(report['passed'])
        self.assertEqual(report['status'], 'failed')
        self.assertTrue(report['suite_identity_matches'])
        self.assertEqual(report['suite']['counts']['tests'], 1)
        self.assertTrue(report['suite']['passed'])

    def test_real_fixture_row_preserves_skip_without_claiming_a_platform_pass(self):
        report = self.real_row(skip=True)
        self.assertFalse(report['passed'])
        self.assertEqual(report['status'], 'failed')
        self.assertTrue(report['suite_identity_matches'])
        self.assertEqual(report['suite']['counts']['skipped'], 1)
        self.assertEqual(report['suite']['cases'][0]['detail'], 'fixture prerequisite unavailable')

    def test_parallel_fixture_row_keeps_exact_cases_runtime_and_module_receipts(self):
        report = self.real_row(workers=2)
        self.assertTrue(report['passed'])
        self.assertTrue(report['suite_identity_matches'])
        self.assertEqual(report['workers'], 2)
        self.assertTrue(report['supervision_matches'])
        suite = report['suite']
        self.assertEqual(suite['process_group'], report['execution']['pid'])
        self.assertTrue(suite['platform_supervised'])
        self.assertEqual(suite['workers'], 2)
        self.assertTrue(suite['exact_case_accounting'])
        self.assertTrue(suite['source_unchanged'])
        self.assertEqual(suite['counts']['tests'], 2)
        self.assertEqual({case['id'] for case in suite['cases']},
                         {'test_example.Example.test_example', 'test_second.Example.test_example'})
        self.assertEqual({run['module'] for run in suite['runs']}, {'test_example', 'test_second'})
        self.assertTrue(platform_runner.suite_passed(suite))
        from copy import deepcopy
        for mutate in (
            lambda r: r.update(workers=True),
            lambda r: r.update(exact_case_accounting=False),
            lambda r: r.update(source_unchanged=False),
            lambda r: r.update(platform_supervised=False),
            lambda r: r.update(process_group=None),
            lambda r: r['runs'][0].update(supervised=False),
            lambda r: r['runs'][0].update(process_group=-1),
            lambda r: r.update(runs=[]),
            lambda r: r.update(runs=[None]),
            lambda r: r['runs'][0].update(exit_code=True),
            lambda r: r['runs'][0].update(exit_code=17),
            lambda r: r['runs'][0].update(outcome='timeout'),
            lambda r: r['runs'][0].update(report_present=False),
            lambda r: r['runs'][0].update(module='foreign'),
            lambda r: r['runs'].append(deepcopy(r['runs'][0])),
        ):
            with self.subTest(mutation=mutate):
                changed = deepcopy(suite)
                mutate(changed)
                self.assertFalse(platform_runner.suite_passed(changed))

    def test_parallel_fixture_row_preserves_real_failures_and_skips(self):
        for kw, outcome in (({'skip': True}, 'skipped'), ({'fail': True}, 'failed')):
            with self.subTest(outcome=outcome):
                report = self.real_row(workers=2, **kw)
                self.assertFalse(report['passed'])
                self.assertEqual(report['status'], 'failed')
                self.assertTrue(report['suite_identity_matches'])
                self.assertEqual(len(report['suite']['cases']), 2)
                self.assertTrue(all(c['outcome'] == outcome for c in report['suite']['cases']))
                self.assertFalse(platform_runner.suite_passed(report['suite']))

    def test_invalid_parallelism_is_rejected_before_creating_output(self):
        with tempfile.TemporaryDirectory() as directory:
            for workers in (0, 9, True, '2', None):
                with self.subTest(workers=workers), self.assertRaisesRegex(ValueError, 'workers'):
                    platform_runner.verify(Path(directory) / 'evidence', workers=workers)
                self.assertFalse((Path(directory) / 'evidence').exists())

    def abort_parallel_fixture(self, *, interrupt):
        """Observe real module/child death, not only the supervisor's exit code."""
        import shutil
        import signal
        import time
        with tempfile.TemporaryDirectory(prefix='parallel cancellation fixture ') as d:
            directory = Path(d)
            source = directory / 'source'
            (source / 'scripts').mkdir(parents=True)
            (source / 'tests').mkdir()
            for name in ('verify_platform.py', 'run_qualification.py', 'release_support.py',
                         'check_planning_foundations.py', 'test.py'):
                shutil.copy2(ROOT / 'scripts' / name, source / 'scripts' / name)
            (source / 'scripts/verify_platform.py').write_text(
                fixture_verify_platform((ROOT / 'scripts/verify_platform.py').read_text()))
            marker = directory / 'started.json'
            (source / 'tests/test_sleep.py').write_text(
                'import unittest, subprocess, sys, time, os, json\nfrom pathlib import Path\n'
                'class Sleeper(unittest.TestCase):\n'
                '    def test_sleep(self):\n'
                '        child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])\n'
                f'        Path({str(marker)!r}).write_text(json.dumps(dict(worker=os.getpid(), '
                'child=child.pid, group=os.getpgrp())))\n'
                '        time.sleep(60)\n')
            output = directory / 'evidence'
            command = [sys.executable, '-B', str(source / 'scripts/verify_platform.py'),
                       '--workers', '2', '--timeout', '60' if interrupt else '5',
                       '--output', str(output)]
            process = subprocess.Popen(command, cwd=source, env=support.clean_environment(),
                                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                       text=True, start_new_session=True)
            owned = None
            def running(pid):
                try:
                    os.kill(pid, 0)
                except ProcessLookupError:
                    return False
                # A killed orphan may await reaping by the container's PID 1;
                # a zombie is dead, not a still-running worker/descendant.
                state = Path('/proc') / str(pid) / 'stat'
                if state.exists():
                    try:
                        return state.read_text().rpartition(')')[2].split()[0] != 'Z'
                    except FileNotFoundError:
                        return False
                return True
            try:
                deadline = time.monotonic() + 15
                while not marker.exists() and process.poll() is None and time.monotonic() < deadline:
                    time.sleep(.02)
                self.assertTrue(marker.exists(), 'fixture module never entered its test')
                owned = json.loads(marker.read_text())
                if interrupt:
                    process.send_signal(signal.SIGINT)
                stdout, _ = process.communicate(timeout=15)
                self.assertEqual(process.returncode, 130 if interrupt else 1, stdout)
                report = json.loads((output / 'result.json').read_text())
                self.assertEqual(report['status'], 'interrupted' if interrupt else 'timeout')
                self.assertFalse(report['passed'])
                self.assertEqual(report['execution']['exit_code'], 130 if interrupt else 124)
                self.assertEqual(report['execution']['pid'], owned['group'])
                self.assertNotEqual(owned['group'], owned['worker'])
                deadline = time.monotonic() + 5
                while any(running(owned[k]) for k in ('worker', 'child')) and time.monotonic() < deadline:
                    time.sleep(.02)
                self.assertFalse(running(owned['worker']), 'module survived row cancellation')
                self.assertFalse(running(owned['child']), 'inherited child survived row cancellation')
            finally:
                # Keep a failing control from leaking the deliberately sleeping
                # fixture. These known fixture groups never include this test.
                if owned is None and marker.exists():
                    owned = json.loads(marker.read_text())
                for group in {process.pid} | ({owned['group']} if owned else set()):
                    self.assertNotEqual(group, os.getpgrp())
                    try:
                        os.killpg(group, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                process.communicate(timeout=10)

    def test_parallel_timeout_terminates_modules_and_inherited_children(self):
        self.abort_parallel_fixture(interrupt=False)

    def test_parallel_interrupt_terminates_modules_and_inherited_children(self):
        self.abort_parallel_fixture(interrupt=True)

    def test_supervised_workers_require_a_dedicated_owner_and_its_timeout(self):
        import run_qualification
        with tempfile.TemporaryDirectory() as d:
            output = Path(d) / 'evidence'
            with mock.patch.object(os, 'getpgrp', return_value=os.getpid() + 1):
                with self.assertRaisesRegex(ValueError, 'dedicated owning process group'):
                    run_qualification.qualify(ROOT, output, platform_supervised=True)
            self.assertFalse(output.exists())
            with self.assertRaisesRegex(ValueError, 'owning process-group timeout'):
                support.run_process(['unused'], cwd=d, env={}, log=Path(d) / 'log',
                                    timeout=1, supervised=True)
            self.assertFalse((Path(d) / 'log').exists())

    def test_ci_matrix_is_small_and_uses_explicit_runtime_and_machine_rows(self):
        matrix = json.loads((ROOT / 'ci/platforms.json').read_text())['include']
        self.assertEqual(len(matrix), 4)
        self.assertEqual(len({x['id'] for x in matrix}), 4)
        self.assertEqual({(x['system'], x['python']) for x in matrix},
                         {('Linux','3.11'), ('Linux','3.13'), ('Darwin','3.11'), ('Darwin','3.13')})
        workflow = (ROOT / '.github/workflows/release-verification.yml').read_text()
        self.assertIn('workflow_dispatch:', workflow)
        self.assertNotIn('pull_request:', workflow)
        self.assertIn('ci/platforms.json', workflow)
        self.assertIn('fail-fast: false', workflow)
        self.assertIn('--bash /bin/bash', workflow)
        self.assertIn('--expect-python', workflow)
        self.assertIn('--expect-system', workflow)
        self.assertIn('if: always()', workflow)
        self.assertIn('contents: read', workflow)


class SourceSelectionTests(unittest.TestCase):
    def test_copy_refreshes_timestamps_including_empty_markers(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / 'source'
            marker = root / 'src/queuetie/py.typed'
            marker.parent.mkdir(parents=True)
            marker.write_bytes(b'')
            marker.chmod(0o640)
            wrapper = root / 'queuetie'
            wrapper.write_bytes(b'wrapper\n')
            wrapper.chmod(0o755)
            # Old enough to distinguish a retained timestamp without making
            # the fixture itself eligible for the host's three-day cleanup.
            old = time.time_ns() - 86_400 * 1_000_000_000
            for path in (marker, wrapper):
                os.utime(path, ns=(old, old))
            before = support.manifest(root)
            target = Path(directory) / 'copy'
            support.copy_sources(root, target)
            for relative in ('src/queuetie/py.typed', 'queuetie'):
                copied = (target / relative).stat()
                self.assertGreater(copied.st_atime_ns, old)
                self.assertGreater(copied.st_mtime_ns, old)
                self.assertEqual((root / relative).stat().st_mtime_ns, old)
            self.assertEqual(support.manifest(target), before)
            self.assertEqual(support.manifest(root), before)

    def test_copy_preserves_modes_and_rejects_symlinks(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)/'source'; root.mkdir()
            (root/'queuetie').write_text('wrapper'); (root/'queuetie').chmod(0o755)
            (root/'unrelated.zip').write_bytes(b'unrelated')
            (root/'tests').mkdir(); (root/'tests/test_example.py').write_text('example')
            (root/'tests/__pycache__').mkdir(); (root/'tests/__pycache__/junk.pyc').write_bytes(b'junk')
            target = Path(directory)/'copy'
            support.copy_sources(root, target)
            self.assertEqual(set(support.manifest(target)), {'queuetie','tests/test_example.py'})
            self.assertEqual((target/'queuetie').stat().st_mode & 0o777, 0o755)
            (root/'tests/link').symlink_to(root/'queuetie')
            with self.assertRaisesRegex(ValueError, 'symlinks'): support.manifest(root)

    def test_named_custom_venvs_locks_and_unrelated_siblings_do_not_ship(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            (root/'scripts').mkdir();(root/'scripts/tool.py').write_text('source')
            (root/'scripts/my-environment').mkdir();(root/'scripts/my-environment/pyvenv.cfg').write_text('home=elsewhere')
            (root/'scripts/.local.lock').write_text('lock')
            (root/'another-project').mkdir();(root/'another-project/main.py').write_text('unrelated')
            (root/'verification').mkdir();(root/'verification/log.txt').write_text('history')
            self.assertEqual(set(support.manifest(root)), {'scripts/tool.py'})
            self.assertEqual(set(support.manifest(root,evidence=True)), {'scripts/tool.py','verification/log.txt'})

    def test_copy_rejects_source_drift(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)/'source';root.mkdir();(root/'README.md').write_text('before')
            original=support.manifest
            count=0
            def changed(folder, **kw):
                nonlocal count
                count+=1
                if count==2: (root/'README.md').write_text('after')
                return original(folder, **kw)
            with mock.patch.object(support,'manifest',side_effect=changed):
                with self.assertRaisesRegex(ValueError,'source changed'):
                    support.copy_sources(root,Path(directory)/'copy')
