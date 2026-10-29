"""26.04 qualification evidence must fail closed on incomplete/changed execution."""
from pathlib import Path
import json
import shutil
import sys
import tempfile
import unittest

SOURCE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SOURCE / 'scripts'))
from release_support import clean_environment
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


class LifecycleQualificationRecordingTests(unittest.TestCase):
    def run_case(self, body, *, timeout=30):
        import subprocess
        with tempfile.TemporaryDirectory(prefix='qt qualification control ') as d:
            root = Path(d) / 'source'
            (root / 'scripts').mkdir(parents=True)
            (root / 'tests').mkdir()
            for name in ('run_qualification.py', 'release_support.py', 'check_planning_foundations.py', 'test.py'):
                shutil.copy2(SOURCE / 'scripts' / name, root / 'scripts' / name)
            (root / 'tests/test_control.py').write_text(body, encoding='utf-8')
            output = Path(d) / 'evidence'
            argv = [sys.executable, '-B', str(root / 'scripts/run_qualification.py'),
                    '--output', str(output), '--workers', '1', '--timeout', str(timeout)]
            result = subprocess.run(argv, cwd=root, env=clean_environment(),
                                    text=True, capture_output=True, timeout=60)
            report = json.loads((output / 'report.json').read_text())
            plan = json.loads((output / 'plan.json').read_text())
            rerun = subprocess.run(argv, cwd=root, env=clean_environment(),
                                   text=True, capture_output=True, timeout=20)
            self.assertNotEqual(rerun.returncode, 0)
            self.assertEqual(json.loads((output / 'report.json').read_text()), report)
            return result, report, plan

    def test_exact_passing_cases_are_recorded_without_reusing_an_existing_directory(self):
        result, report, plan = self.run_case('import unittest\nclass Control(unittest.TestCase):\n'
                                            '    def test_pass(self): self.assertEqual(1, 1)\n')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(report['complete'])
        self.assertTrue(report['exact_case_accounting'])
        self.assertTrue(report['source_unchanged'])
        self.assertEqual([c['id'] for c in report['cases']], plan['expected'])
        self.assertEqual(report['counts']['tests'], 1)

    def test_skip_and_expected_failure_cannot_qualify(self):
        for decorator, body in (('@unittest.skip("control")', 'pass'),
                                ('@unittest.expectedFailure', 'self.fail("control")')):
            with self.subTest(decorator=decorator):
                result, report, _ = self.run_case('import unittest\nclass Control(unittest.TestCase):\n'
                                                 f'    {decorator}\n    def test_case(self): {body}\n')
                self.assertEqual(result.returncode, 1)
                self.assertFalse(report['complete'])
                self.assertTrue(report['exact_case_accounting'])
                self.assertTrue(report['issues'])

    def test_subtest_failure_retains_diagnostic_outcome_and_refuses_complete_accounting(self):
        result, report, _ = self.run_case('import unittest\nclass Control(unittest.TestCase):\n'
            '    def test_case(self):\n        with self.subTest(label="failure-control"):\n'
            '            self.assertEqual(1, 2)\n')
        self.assertEqual(result.returncode, 1)
        self.assertFalse(report['complete'])
        self.assertEqual(report['counts']['failures'], 1)
        self.assertIn('failure-control', report['cases'][0]['id'])
        self.assertIn('1 != 2', report['cases'][0]['detail'])

    def test_changed_source_cannot_qualify_even_with_passing_cases(self):
        result, report, _ = self.run_case('import unittest\nfrom pathlib import Path\n'
            'class Control(unittest.TestCase):\n    def test_case(self):\n'
            '        with Path(__file__).open("a") as stream: stream.write("\\n# changed input\\n")\n')
        self.assertEqual(result.returncode, 1)
        self.assertFalse(report['complete'])
        self.assertFalse(report['source_unchanged'])
        self.assertEqual(report['counts']['failures'], 0)
        self.assertTrue(report['exact_case_accounting'])

    def test_killed_module_cannot_be_replaced_by_a_passing_summary(self):
        result, report, _ = self.run_case('import unittest\nimport os\n'
            'class Control(unittest.TestCase):\n    def test_case(self): os._exit(17)\n')
        self.assertEqual(result.returncode, 1)
        self.assertFalse(report['complete'])
        self.assertFalse(report['exact_case_accounting'])
        self.assertEqual(report['runs'][0]['exit_code'], 17)
        self.assertFalse(report['runs'][0]['report_present'])
        self.assertEqual(report['cases'], [])
