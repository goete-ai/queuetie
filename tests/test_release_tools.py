"""Release evidence must distinguish execution, skips, setup failures, and source drift."""
from __future__ import annotations

from contextlib import redirect_stderr, redirect_stdout
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import release_support as support
import verify_platform as platform_runner

spec = importlib.util.spec_from_file_location('queuetie_test_runner', ROOT / 'scripts/test.py')
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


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
                value = subprocess.run([str(script)], env=env, text=True, capture_output=True, timeout=15)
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
