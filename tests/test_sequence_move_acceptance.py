"""G25.1 checks reference completeness and honest binding to recorded execution.

The shared miniature recorder harness executes two real fixture checks. It is
checker test data, never evidence that the product's complete suite passed.
Product behavior remains owned by the retained move/transfer/sequence tests.
"""
from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
import io
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import check_sequence_moves as checker
import test_disposition_foundation_contract as recorder_harness
from release_support import digest, manifest


class SequenceMoveAcceptanceMapTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.document = checker.read_json(ROOT / checker.DEFAULT_MAP)
        cls.inventory = checker.discover_tests(ROOT)

    def test_static_map_resolves_every_member_without_running_or_claiming_passing_tests(self):
        before = manifest(ROOT)
        with mock.patch.object(unittest.TestCase, 'run', side_effect=AssertionError('executed a test')):
            result = checker.check_acceptance(ROOT)
        self.assertEqual(result['task'], 'G25.1')
        self.assertTrue(result['map_valid'])
        self.assertIsNone(result['evidence'])
        self.assertNotIn('passed', result)
        self.assertEqual({row['id'] for row in result['requirements']}, checker.TASKS)
        runtime = {name for row in result['requirements'] for name in row['runtime_tests']}
        self.assertLessEqual(checker.QUALIFICATION_MODES, runtime)
        self.assertTrue(any(name.startswith('test_sequences.') for name in runtime))
        self.assertTrue(all('passed_runtime_tests' not in row for row in result['requirements']))
        self.assertFalse(any(name.startswith(checker.ORACLES) for name in runtime))
        self.assertEqual(set(result['boundaries']['deferred_gates']), {'G26.1', 'G27.1'})
        self.assertEqual(result['inputs_sha256'][checker.DEFAULT_MAP],
                         digest((ROOT / checker.DEFAULT_MAP).read_bytes()))
        self.assertEqual(manifest(ROOT), before)

    def test_each_member_and_its_required_coverage_must_remain_present(self):
        for index, member in enumerate(self.document['requirements']):
            document = deepcopy(self.document)
            del document['requirements'][index]
            with self.subTest(member=member['id']), self.assertRaisesRegex(ValueError, 'omits member'):
                checker.validate_map(ROOT, document, self.inventory)
            document = deepcopy(self.document)
            document['requirements'][index]['areas'].pop()
            with self.subTest(area=member['id']), self.assertRaisesRegex(ValueError, 'required areas'):
                checker.validate_map(ROOT, document, self.inventory)
        document = deepcopy(self.document)
        document['requirements'].append(deepcopy(document['requirements'][0]))
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            checker.validate_map(ROOT, document, self.inventory)

    def test_installation_legacy_and_real_process_ownership_cannot_be_omitted(self):
        for prefix in sorted(checker.QUALIFICATION_MODES) + ['test_sequences.',
                                                           'test_sequence_move_qualification_recovery.']:
            document = deepcopy(self.document)
            member = next(row for row in document['requirements'] if row['id'] == '25.06')
            member['runtime_tests'] = [name for name in member['runtime_tests'] if not name.startswith(prefix)]
            with self.subTest(prefix=prefix), self.assertRaisesRegex(ValueError, 'qualification must'):
                checker.validate_map(ROOT, document, self.inventory)

    def test_test_only_oracles_cannot_be_used_as_runtime_or_runtime_as_contract(self):
        document = deepcopy(self.document)
        document['requirements'][0]['runtime_tests'] = document['requirements'][0]['contract_tests'][:1]
        with self.assertRaisesRegex(ValueError, 'oracle cannot prove runtime'):
            checker.validate_map(ROOT, document, self.inventory)
        document = deepcopy(self.document)
        document['requirements'][0]['contract_tests'] = document['requirements'][0]['runtime_tests'][:1]
        with self.assertRaisesRegex(ValueError, 'contract-only test classification'):
            checker.validate_map(ROOT, document, self.inventory)

    def test_missing_clauses_fixtures_support_files_and_exact_test_ids_fail_closed(self):
        changes = (
            lambda row: row['clauses'][0].update(heading='## Missing clause'),
            lambda row: row['fixtures'][0].update(pointer='/missing'),
            lambda row: row['fixtures'][0]['ids'].append('missing-case'),
            lambda row: row['support_files'].append('tests/missing_support.py'),
            lambda row: row['runtime_tests'].append('test_sequence_transfer_engine.Missing.test_case'),
            lambda row: row['clauses'][0].update(path='../outside.md'),
            lambda row: row['fixtures'][0].update(path='/tmp/outside.json'),
        )
        for change in changes:
            document = deepcopy(self.document)
            change(document['requirements'][0])
            with self.subTest(change=change), self.assertRaises(ValueError):
                checker.validate_map(ROOT, document, self.inventory)

    def test_scope_cannot_close_future_gates_or_relax_the_explicit_boundaries(self):
        for change in (
            lambda doc: doc['implemented_tasks'].append('26.01'),
            lambda doc: doc['boundaries']['deferred_gates'].remove('G26.1'),
            lambda doc: doc['boundaries'].update(deferred_workflows=[]),
            lambda doc: doc['boundaries'].update(platform_limits=[]),
        ):
            document = deepcopy(self.document)
            change(document)
            with self.subTest(change=change), self.assertRaises(ValueError):
                checker.validate_map(ROOT, document, self.inventory)
        with self.assertRaisesRegex(ValueError, 'requires actual suite evidence'):
            checker.check_acceptance(ROOT, allow_tracker_progress=True)

    def test_cli_writes_only_a_fresh_map_report_and_never_overwrites_evidence(self):
        with tempfile.TemporaryDirectory(prefix='sequence acceptance cli ') as directory:
            output = Path(directory) / 'new.json'
            with redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()) as stderr:
                self.assertEqual(checker.main(['--root', str(ROOT), '--output', str(output)]), 0)
            self.assertEqual(stderr.getvalue(), '')
            self.assertEqual(json.loads(stdout.getvalue()), checker.read_json(output))
            original = output.read_bytes()
            self.assertIsNone(checker.read_json(output)['evidence'])
            with redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()) as stderr:
                self.assertEqual(checker.main(['--root', str(ROOT), '--output', str(output)]), 1)
            self.assertEqual(stdout.getvalue(), '')
            self.assertIn('fresh checker output', stderr.getvalue())
            self.assertEqual(output.read_bytes(), original)


class SequenceMoveAcceptanceEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Reuse the maintained actual recorder harness, not its test methods and
        # not hand-authored passing timestamps, process receipts or outcomes.
        recorder_harness.DispositionFoundationEvidenceTests.setUpClass.__func__(cls)
        with mock.patch.dict(sys.modules):
            cls.inventory = checker.discover_tests(cls.root)

    @classmethod
    def tearDownClass(cls):
        cls.temporary.cleanup()

    def setUp(self):
        self.evidence = self.root / 'verification' / self._testMethodName
        shutil.copytree(self.source, self.evidence)

    def test_actual_small_harness_pass_is_never_accepted_as_the_complete_product_suite(self):
        result = checker.check_suite(self.root, self.evidence, self.inventory)
        self.assertTrue(result['complete'])
        self.assertEqual(result['counts']['tests'], 2)
        self.assertEqual(result['report_sha256'], digest((self.evidence / 'report.json').read_bytes()))
        with self.assertRaisesRegex(ValueError, 'complete current discovered inventory'):
            checker.check_acceptance(ROOT, suite=self.evidence)

    def test_missing_failing_and_incomplete_evidence_cannot_be_bound_to_acceptance(self):
        path = self.evidence / 'report.json'
        original = path.read_bytes()
        path.unlink()
        with self.assertRaisesRegex(ValueError, 'missing, nonregular or linked file'):
            checker.check_acceptance(ROOT, suite=self.evidence)
        for change in (dict(passed=False), dict(complete=False), dict(source_unchanged=False)):
            value = json.loads(original)
            value.update(change)
            path.write_text(json.dumps(value), encoding='utf-8')
            with self.subTest(change=change), self.assertRaises(ValueError):
                checker.check_acceptance(ROOT, suite=self.evidence)
        with self.assertRaisesRegex(ValueError, 'suite directory is missing'):
            checker.check_acceptance(ROOT, suite=self.evidence / 'missing')

    def test_stale_tested_inputs_are_rejected_even_with_tracker_progress_allowance(self):
        path = self.root / 'tests/fixtures/harness.json'
        original = path.read_bytes()
        try:
            path.write_bytes(original + b'\n')
            with self.assertRaisesRegex(ValueError, 'qualified source inputs changed'):
                checker.check_suite(self.root, self.evidence, self.inventory, allow_tracker_progress=True)
        finally:
            path.write_bytes(original)
        self.assertTrue(checker.check_suite(self.root, self.evidence, self.inventory)['complete'])


if __name__ == '__main__':
    unittest.main()
