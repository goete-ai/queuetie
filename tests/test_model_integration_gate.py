"""G22.1 gate accounting and admission controls (not substitute product evidence).

Synthetic records below exercise the reporter only. The gate also executes the
real packaging, corpus, lifecycle, bounded-work and documentation test owners.
"""
from __future__ import annotations

from copy import deepcopy
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import check_model_integration as gate


class ModelIntegrationAccountingTests(unittest.TestCase):
    def setUp(self):
        self.expected = {'test_example': ['test_example.Case.test_one', 'test_example.Case.test_two']}
        self.report = dict(passed=True, complete=True,
            counts=dict(tests=2, discovered=2, failures=0, errors=0, skipped=0,
                        expected_failures=0, unexpected_successes=0),
            cases=[dict(id=name, outcome='passed') for name in self.expected['test_example']])

    def test_complete_exact_execution_is_accepted_without_mutating_inputs(self):
        original = deepcopy(self.report)
        actual = gate.summarize_suite(self.report, self.expected)
        self.assertTrue(actual['complete'])
        self.assertTrue(actual['modules']['test_example']['complete'])
        self.assertEqual(actual['nonpassing'], [])
        self.assertEqual(actual['missing'], [])
        self.assertEqual(self.report, original)

    def test_failed_skipped_expected_failure_and_error_are_never_accepted(self):
        for outcome in ('failed', 'error', 'skipped', 'expected_failure', 'unexpected_success'):
            with self.subTest(outcome=outcome):
                report = deepcopy(self.report)
                report['cases'][0].update(outcome=outcome, detail='synthetic reporter control')
                actual = gate.summarize_suite(report, self.expected)
                self.assertFalse(actual['complete'])
                self.assertFalse(actual['modules']['test_example']['complete'])
                self.assertEqual(actual['nonpassing'][0]['detail'], 'synthetic reporter control')

    def test_missing_duplicate_and_unexpected_cases_cannot_replace_execution(self):
        for change in ('missing', 'duplicate', 'unexpected', 'different-id'):
            with self.subTest(change=change):
                report = deepcopy(self.report)
                if change == 'missing':
                    report['cases'].pop()
                elif change == 'duplicate':
                    report['cases'].append(deepcopy(report['cases'][0]))
                elif change == 'unexpected':
                    report['cases'].append(dict(id='test_other.Case.test_elsewhere', outcome='passed'))
                else:
                    report['cases'][0]['id'] = 'test_other.Case.test_elsewhere'
                self.assertFalse(gate.summarize_suite(report, self.expected)['complete'])

    def test_failed_subtest_is_not_hidden_by_successful_parent(self):
        self.report['cases'].append(dict(id=self.expected['test_example'][0] + ' (row=2)',
                                         outcome='failed', detail='synthetic subtest'))
        actual = gate.summarize_suite(self.report, self.expected)
        self.assertFalse(actual['complete'])
        self.assertFalse(actual['modules']['test_example']['complete'])
        self.assertEqual(len(actual['unexpected']), 1)

    def test_success_labels_cannot_replace_strict_counts(self):
        for key in self.report['counts']:
            for value in (False, True, '0', -1, None, 100):
                with self.subTest(count=key, value=value):
                    report = deepcopy(self.report)
                    report['counts'][key] = value
                    self.assertFalse(gate.summarize_suite(report, self.expected)['complete'])
        for key in ('passed', 'complete'):
            for value in (False, 1, 'true', None):
                with self.subTest(label=key, value=value):
                    report = deepcopy(self.report)
                    report[key] = value
                    self.assertFalse(gate.summarize_suite(report, self.expected)['complete'])

    def test_malformed_case_or_count_containers_cannot_pass(self):
        for key, values in (('cases', (None, {}, [None], [{'outcome': 'passed'}])),
                            ('counts', (None, [], {}))):
            for value in values:
                with self.subTest(key=key, value=value):
                    report = deepcopy(self.report)
                    report[key] = value
                    self.assertFalse(gate.summarize_suite(report, self.expected)['complete'])

    def test_empty_or_duplicate_expected_scope_is_rejected(self):
        for expected in ({}, {'test_empty': []}, {'test_example': self.expected['test_example'] * 2}):
            with self.subTest(expected=expected):
                with self.assertRaisesRegex(ValueError, 'nonempty and unique'):
                    gate.summarize_suite(self.report, expected)

    def test_every_member_has_maintained_owners_and_shared_work_runs_once(self):
        self.assertEqual(set(gate.MEMBERS), {f'22.{n:02d}' for n in range(1, 7)})
        self.assertEqual(len(gate.MODULES), len(set(gate.MODULES)))
        self.assertEqual(gate.MODULES.count('test_first_party_packaging'), 1)
        self.assertEqual(gate.MODULES.count('test_model_units'), 1)
        self.assertIn('test_model_integration_gate', gate.MODULES)
        self.assertNotIn('test_distribution', gate.MODULES,
                         'the full downstream distribution audit is not a focused gate prerequisite')
        for modules in gate.MEMBERS.values():
            self.assertTrue(modules)
            for module in modules:
                self.assertTrue((ROOT / 'tests' / (module + '.py')).is_file(), module)
        guide = (ROOT / 'docs/MODEL-INTEGRATION-ACCEPTANCE.md').read_text(encoding='utf-8')
        for member in gate.MEMBERS:
            self.assertIn(f'`{member}`', guide)
        for capability in ('MODEL-COVERAGE.md', 'check --generated', 'source', 'wrapper',
                           'wheel', 'editable', 'G23.1', 'G07.1'):
            self.assertIn(capability, guide)

    def test_failed_import_and_empty_owner_fail_before_suite_execution(self):
        with patch.object(gate, 'MODULES', ('test_missing_g22_1_owner',)):
            with self.assertRaisesRegex(ValueError, 'unloadable test owner'):
                gate.load_scope()
        with patch.object(gate, 'MODULES', ('json',)):
            with self.assertRaisesRegex(ValueError, 'empty, duplicate'):
                gate.load_scope()


class UnexpectedQualificationStage(BaseException):
    """Raised by sentinels; BaseException so no runner handler can absorb it."""


class ModelIntegrationAdmissionTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='qt G22.1 reporter ')
        self.addCleanup(self.temporary.cleanup)
        # Deliberately unresolved: on macOS this is the default /var/... spelling
        # of a /private/var/... directory, which admission must still recognize.
        self.base = Path(self.temporary.name)
        self.root = self.base / 'source'
        self.root.mkdir()
        (self.root / 'README.md').write_text('Synthetic reporter fixture.\n', encoding='utf-8')
        self.output = self.base / 'evidence'
        self.root_patch = patch.object(gate, 'ROOT', self.root)
        self.root_patch.start()
        self.addCleanup(self.root_patch.stop)
        # These tests drive qualify() themselves, also when the real G22.1 gate
        # runs this module; clear its reentry marker explicitly for them only.
        # Discovery and execution are sentinels: reaching either fails at once
        # instead of starting the real suite, which contains this module.
        self.reached = []
        for patcher in (patch.dict(os.environ), patch.object(gate, 'load_scope', self.sentinel('discovery')),
                        patch.object(gate, 'run_suite', self.sentinel('execution'))):
            patcher.start()
            self.addCleanup(patcher.stop)
        os.environ.pop(gate.SCOPE_VARIABLE, None)

    def sentinel(self, stage):
        def reached(*args, **kwargs):
            self.reached.append(stage)
            raise UnexpectedQualificationStage(stage + ' reached by an admission test')
        return reached

    def refuse_before_work(self, destination, error, message):
        """Admission must refuse before snapshot, startup, discovery or execution."""
        with patch.object(gate, 'manifest', self.sentinel('snapshot')), \
                patch.object(gate, 'startup_check', self.sentinel('startup')), \
                patch.object(gate, 'qualification_environment', self.sentinel('environment')):
            with self.assertRaisesRegex(error, message):
                gate.qualify(destination)
        self.assertEqual(self.reached, [])

    def test_existing_output_and_source_aliases_are_rejected_without_writes(self):
        self.output.mkdir()
        old = self.output / 'report.json'
        old.write_bytes(b'earlier evidence\n')
        self.refuse_before_work(self.output, FileExistsError, 'exists')
        self.assertEqual(old.read_bytes(), b'earlier evidence\n')
        alias = self.base / 'alias'
        alias.symlink_to(self.root, target_is_directory=True)
        resolved = self.root.resolve()
        before = sorted(path.relative_to(self.base) for path in self.base.rglob('*'))
        for destination in (self.root, self.root / 'evidence', self.root / 'nested/evidence',
                            alias, alias / 'evidence', resolved / 'evidence'):
            with self.subTest(destination=destination):
                self.refuse_before_work(destination, ValueError, 'outside the source tree')
        # The source itself reached through an alias, with a canonical output.
        with patch.object(gate, 'ROOT', alias):
            self.refuse_before_work(resolved / 'evidence', ValueError, 'outside the source tree')
        self.assertEqual(sorted(path.relative_to(self.base) for path in self.base.rglob('*')), before)
        self.assertEqual((self.root / 'README.md').read_text(), 'Synthetic reporter fixture.\n')

    def test_bypassed_admission_is_a_bounded_failure_without_nested_qualification(self):
        # A broken admission check must fail the admission test promptly. Run the
        # admission test itself with admission disabled and observe the outcome.
        broken = patch.object(gate, 'outside_source', lambda root, output: Path(output).resolve())
        case = type(self)('test_existing_output_and_source_aliases_are_rejected_without_writes')
        stream = io.StringIO()
        with broken:
            result = unittest.TextTestRunner(stream=stream, verbosity=0).run(unittest.TestSuite([case]))
        self.assertFalse(result.wasSuccessful(), stream.getvalue())
        self.assertEqual(result.testsRun, 1)
        self.assertIn('reached by an admission test', stream.getvalue())
        # The first stage after admission stopped each attempt; nothing went on
        # to discover or execute the real suite.
        self.assertIn('snapshot', case.reached)
        self.assertFalse({'discovery', 'execution'} & set(case.reached))

    def test_same_scope_reentry_is_refused_before_any_work(self):
        self.assertNotIn(gate.SCOPE, gate.active_scopes())
        with patch.object(gate, 'manifest', self.sentinel('snapshot')):
            with gate.qualification_environment(self.output) as env:
                self.assertIn(gate.SCOPE, gate.active_scopes(env))
                self.refuse_before_work(self.base / 'nested evidence', RuntimeError, 'already running')
            self.assertFalse((self.base / 'nested evidence').exists())
        # Other enclosing scopes are retained, not replaced, by the marker.
        os.environ[gate.SCOPE_VARIABLE] = 'outer'
        with gate.qualification_environment(self.output) as env:
            self.assertEqual(gate.active_scopes(env), ['outer', gate.SCOPE])

    def test_snapshot_failure_retains_diagnostic_and_cannot_claim_success(self):
        with patch.object(gate, 'manifest', side_effect=OSError('synthetic snapshot failure')):
            with self.assertRaisesRegex(OSError, 'synthetic snapshot failure'):
                gate.qualify(self.output)
        report = json.loads((self.output / 'report.json').read_text())
        self.assertFalse(report['passed'])
        self.assertFalse(report['complete'])
        self.assertEqual(report['status'], 'failed')
        self.assertIn('synthetic snapshot failure', report['traceback'])
        self.assertNotIn('generated', report)
        # 35.02: the report names the temporary root actually used, unrewritten.
        root = report['environment']['temporary_root']
        self.assertEqual(root['root'], tempfile.gettempdir())
        self.assertEqual(root['canonical'], os.path.realpath(tempfile.gettempdir()))
        self.assertIs(root['aliased'], os.path.normpath(root['root']) != root['canonical'])

    def test_environment_has_private_home_no_inherited_secrets_and_restores_on_error(self):
        with patch.dict(os.environ, {'G22_TEST_SECRET': 'synthetic-only',
                                    'PYTHONSTARTUP': '/not-executed',
                                    'PIP_INDEX_URL': 'https://invalid.example/never-used'}):
            before = dict(os.environ)
            with self.assertRaisesRegex(RuntimeError, 'synthetic interruption'):
                with gate.qualification_environment(self.output) as env:
                    self.assertNotIn('G22_TEST_SECRET', env)
                    self.assertNotIn('PYTHONSTARTUP', env)
                    self.assertNotIn('PIP_INDEX_URL', env)
                    self.assertEqual(env['PIP_NO_INDEX'], '1')
                    self.assertEqual(env['PIP_CONFIG_FILE'], os.devnull)
                    self.assertEqual(Path(env['HOME']).stat().st_mode & 0o777, 0o700)
                    self.assertEqual(env['QUEUETIE_PACKAGING_EVIDENCE'], str(self.output / 'packaging.json'))
                    home = Path(env['HOME'])
                    raise RuntimeError('synthetic interruption')
            self.assertEqual(dict(os.environ), before)
            self.assertFalse(home.exists())

    def test_startup_probe_executes_normal_child_and_cleans_up(self):
        self.output.mkdir()
        with gate.qualification_environment(self.output) as env:
            report = gate.startup_check(self.output, env)
        self.assertTrue(report['passed'], report)
        self.assertEqual(report['exit_status'], 0)
        self.assertEqual(report['data']['hook'], report['expected_hook'])
        self.assertEqual(report['data']['probe'], report['expected_hook'])
        # Identity is the file: Homebrew's child reports its Cellar path once the
        # probe hook shadows Homebrew's own sitecustomize (44.13).
        self.assertTrue(os.path.samefile(report['data']['executable'], sys.executable))
        self.assertIn(report['executable_match'], ('exact', 'same_file'))
        self.assertEqual(report['expected_executable'], sys.executable)
        self.assertFalse(Path(report['expected_hook']).parent.exists())
        self.assertEqual(json.loads((self.output / 'startup.stdout').read_text()), report['data'])

    def child_reporting(self, executable, hook=None):
        """Run startup_check with a child that reports `executable` and loads `hook`."""
        def run(argv, **options):
            prefix = options['env']['PYTHONPATH'].split(os.pathsep)[0]
            expected = str(Path(prefix) / 'sitecustomize.py')
            stdout = json.dumps(dict(pid=4321, executable=executable,
                                     hook=hook or expected, probe=hook or expected))
            return subprocess.CompletedProcess(argv, 0, stdout, '')
        with patch.object(gate.subprocess, 'run', side_effect=run):
            return gate.startup_check(self.output, {})

    def test_startup_probe_accepts_the_same_interpreter_through_another_path(self):
        self.output.mkdir()
        with tempfile.TemporaryDirectory() as temporary:
            alias = Path(temporary) / 'python-alias'
            alias.symlink_to(sys.executable)
            report = self.child_reporting(str(alias))
            self.assertTrue(report['passed'], report)
            self.assertEqual(report['executable_match'], 'same_file')
            self.assertEqual(report['data']['executable'], str(alias))
        report = self.child_reporting(sys.executable)
        self.assertTrue(report['passed'], report)
        self.assertEqual(report['executable_match'], 'exact')

    def test_startup_probe_refuses_another_interpreter_even_with_its_hook(self):
        self.output.mkdir()
        with tempfile.TemporaryDirectory() as temporary:
            other = Path(temporary) / 'python-other'
            other.write_bytes(Path(sys.executable).read_bytes()[:64])
            missing = str(Path(temporary) / 'missing-python')
            for executable in (str(other), missing, 'python3', '', None, 7):
                with self.subTest(executable=executable):
                    report = self.child_reporting(executable)
                    self.assertFalse(report['passed'])
                    self.assertIsNone(report['executable_match'])
        # A matching interpreter with a shadowed hook still fails (unchanged guard).
        report = self.child_reporting(sys.executable, hook='/global/sitecustomize.py')
        self.assertFalse(report['passed'])
        self.assertEqual(report['executable_match'], 'exact')

    def test_shadowed_failed_or_malformed_startup_never_claims_product_coverage(self):
        self.output.mkdir()
        shadowed = json.dumps(dict(pid=1234, executable=sys.executable,
                                  hook='/global/sitecustomize.py', probe=None))
        for code, stdout in ((0, shadowed), (2, shadowed), (0, 'not JSON'),
                             (0, '[]'), (0, '{}')):
            with self.subTest(code=code, stdout=stdout):
                child = subprocess.CompletedProcess([], code, stdout, 'synthetic startup diagnostic')
                with patch.object(gate.subprocess, 'run', return_value=child) as run:
                    report = gate.startup_check(self.output, {'PYTHONPATH': 'prior', 'ONLY': 'test'})
                self.assertFalse(report['passed'])
                self.assertEqual(report['exit_status'], code)
                child_env = run.call_args.kwargs['env']
                self.assertEqual(child_env['ONLY'], 'test')
                self.assertTrue(child_env['PYTHONPATH'].endswith(os.pathsep + 'prior'))
                self.assertEqual(run.call_args.kwargs['cwd'], self.root)
                self.assertEqual((self.output / 'startup.stdout').read_text(), stdout)
                self.assertEqual((self.output / 'startup.stderr').read_text(), 'synthetic startup diagnostic')
                self.assertFalse(Path(report['expected_hook']).parent.exists())

    def test_failed_startup_stops_before_product_suite_without_overriding_hooks(self):
        startup = dict(passed=False, data=dict(hook='/global/sitecustomize.py'))
        with patch.object(gate, 'startup_check', return_value=startup), \
                patch.object(gate, 'load_scope') as load:
            with self.assertRaisesRegex(ValueError, 'clean virtual environment'):
                gate.qualify(self.output)
        load.assert_not_called()
        report = json.loads((self.output / 'report.json').read_text())
        self.assertEqual(report['startup'], startup)
        child = report['environment']['child_temporary_root']
        self.assertEqual(child['policy'], 'explicit TMPDIR')
        self.assertEqual(child['root'], child['tmpdir'])
        self.assertTrue(Path(child['tmpdir']).name == 'tmp' and 'queuetie G22.1' in child['tmpdir'])
        self.assertFalse(report['complete'])
        self.assertFalse(report['passed'])
        self.assertNotIn('tests', report)
        self.assertNotIn('members', report)
        self.assertIn('startup hooks shadow the test guards', report['traceback'])

    def test_generated_check_requires_actual_success_and_preserves_streams(self):
        self.output.mkdir()
        for code, stdout, accepted in ((0, '{"result":"ok"}', True),
                                      (2, '{"result":"ok"}', False),
                                      (0, '{"result":"stale"}', False),
                                      (0, 'not JSON', False), (0, '[]', False)):
            with self.subTest(code=code, stdout=stdout):
                child = subprocess.CompletedProcess([], code, stdout, 'synthetic diagnostic')
                with patch.object(gate.subprocess, 'run', return_value=child) as run:
                    report = gate.generated_check(self.output, {'ONLY': 'test'})
                self.assertIs(report['passed'], accepted)
                self.assertEqual(report['exit_status'], code)
                self.assertEqual(report['cwd'], '.')
                self.assertEqual(report['argv'][-2:], ['check', '--generated'])
                self.assertNotIn('sync', report['argv'])
                self.assertEqual(run.call_args.kwargs['env'], {'ONLY': 'test'})
                self.assertEqual((self.output / 'generated.stdout').read_text(), stdout)
                self.assertEqual((self.output / 'generated.stderr').read_text(), 'synthetic diagnostic')

    def test_cli_interrupt_returns_130_not_success(self):
        with patch.object(gate, 'qualify', side_effect=KeyboardInterrupt):
            self.assertEqual(gate.main(['--output', str(self.output)]), 130)


if __name__ == '__main__':
    unittest.main()
