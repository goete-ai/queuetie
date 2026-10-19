"""G27.1 acceptance mapping is not product execution or permission to close gates.

The miniature evidence harness executes two real fixture checks. Its results
exercise refusal controls and are never offered as complete product evidence.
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
import check_rejected_items as checker
import test_disposition_foundation_contract as recorder_harness
from release_support import digest, manifest


class RejectedAcceptanceMapTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.document = checker.read_json(ROOT / checker.DEFAULT_MAP)
        cls.inventory = checker.discover_tests(ROOT)

    def test_map_resolves_all_members_and_runtime_owners_without_claiming_execution(self):
        before = manifest(ROOT)
        with mock.patch.object(unittest.TestCase, 'run', side_effect=AssertionError('executed a test')):
            result = checker.check_acceptance(ROOT)
        self.assertTrue(result['map_valid'])
        self.assertEqual(result['task'], 'G27.1')
        self.assertIsNone(result['evidence'])
        self.assertNotIn('passed', result)
        self.assertEqual({r['id'] for r in result['requirements']}, checker.TASKS)
        for row in result['requirements']:
            self.assertNotIn('passed_runtime_tests', row)
            modules = tuple({p for owners in checker.AREA_OWNERS[row['id']].values() for p in owners})
            self.assertEqual(set(row['runtime_tests']), {n for n in self.inventory if n.startswith(modules)})
            self.assertEqual(set(row['runtime_tests']), {n for ids in row['coverage'].values() for n in ids})
            self.assertLessEqual(checker.INSTALLATIONS[row['id']], set(row['coverage']['installation-modes']))
        self.assertEqual(result['inputs_sha256'][checker.DEFAULT_MAP],
                         digest((ROOT / checker.DEFAULT_MAP).read_bytes()))
        self.assertEqual(manifest(ROOT), before)

    def test_each_member_and_each_required_area_must_be_present(self):
        for index, row in enumerate(self.document['requirements']):
            document = deepcopy(self.document)
            del document['requirements'][index]
            with self.subTest(member=row['id']), self.assertRaisesRegex(ValueError, 'omits member'):
                checker.validate_map(ROOT, document, self.inventory)
            for area in row['coverage']:
                document = deepcopy(self.document)
                del document['requirements'][index]['coverage'][area]
                with self.subTest(member=row['id'], area=area), self.assertRaisesRegex(ValueError, 'coverage areas'):
                    checker.validate_map(ROOT, document, self.inventory)
        document = deepcopy(self.document)
        document['requirements'].append(deepcopy(document['requirements'][0]))
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            checker.validate_map(ROOT, document, self.inventory)

    def test_runtime_inventory_cannot_be_trimmed_to_convenient_passing_cases(self):
        for index, row in enumerate(self.document['requirements']):
            document = deepcopy(self.document)
            member = document['requirements'][index]
            name = next(n for n in row['runtime_tests'] if '_integration.' not in n
                        and all(len(ids) > 1 for ids in row['coverage'].values() if n in ids))
            member['runtime_tests'].remove(name)
            for ids in member['coverage'].values():
                if name in ids:
                    ids.remove(name)
            with self.subTest(member=row['id']), self.assertRaisesRegex(ValueError, 'complete current runtime inventory'):
                checker.validate_map(ROOT, document, self.inventory)

    def test_area_requires_nonempty_exact_runtime_witnesses_from_its_actual_owner(self):
        for value in ([], ['test_missing.Owner.test_case']):
            document = deepcopy(self.document)
            document['requirements'][0]['coverage']['publication-recovery-and-concurrency'] = value
            with self.subTest(value=value), self.assertRaises(ValueError):
                checker.validate_map(ROOT, document, self.inventory)
        document = deepcopy(self.document)
        member = document['requirements'][0]
        member['coverage']['publication-recovery-and-concurrency'] = member['coverage']['installation-modes'][:1]
        with self.assertRaisesRegex(ValueError, 'actual runtime owner'):
            checker.validate_map(ROOT, document, self.inventory)

    def test_every_installation_and_positive_provider_guard_remains_explicit(self):
        for index, row in enumerate(self.document['requirements']):
            for name in checker.INSTALLATIONS[row['id']]:
                document = deepcopy(self.document)
                member = document['requirements'][index]
                member['coverage']['installation-modes'].remove(name)
                with self.subTest(member=row['id'], installation=name), self.assertRaises(ValueError):
                    checker.validate_map(ROOT, document, self.inventory)
        document = deepcopy(self.document)
        document['requirements'][-1]['coverage']['provider-free-positive-controls'] = [
            next(n for n in sorted(checker.INSTALLATIONS['27.05']) if n.startswith('test_planning_lifecycle_qualification.'))]
        with self.assertRaisesRegex(ValueError, 'requirement ownership|positive provider guard'):
            checker.validate_map(ROOT, document, self.inventory)
        document = deepcopy(self.document)
        document['requirements'][-1]['coverage']['connected-workflow-and-real-refusals'].pop()
        with self.assertRaisesRegex(ValueError, 'installation-specific failure evidence'):
            checker.validate_map(ROOT, document, self.inventory)

    def test_oracles_and_checker_tests_cannot_be_relabeled_as_runtime_behavior(self):
        oracle = next(n for n in self.inventory if n.startswith(checker.ORACLES))
        document = deepcopy(self.document)
        document['requirements'][0]['runtime_tests'].append(oracle)
        with self.assertRaisesRegex(ValueError, 'oracle cannot prove runtime'):
            checker.validate_map(ROOT, document, self.inventory)
        document = deepcopy(self.document)
        document['requirements'][0]['contract_tests'] = document['requirements'][0]['runtime_tests'][:1]
        with self.assertRaisesRegex(ValueError, 'contract-only test classification'):
            checker.validate_map(ROOT, document, self.inventory)
        document = deepcopy(self.document)
        row = document['requirements'][0]
        row['runtime_tests'].append(self.id())
        row['coverage']['explicit-rejection-and-effects'].append(self.id())
        with self.assertRaisesRegex(ValueError, 'actual runtime owner'):
            checker.validate_map(ROOT, document, self.inventory)

    def test_missing_clauses_fixture_files_and_test_ids_fail_closed(self):
        changes = (
            lambda r: r['clauses'][0].update(heading='## Missing acceptance clause'),
            lambda r: r['clauses'][0].update(path='../outside.md'),
            lambda r: r['clauses'][0].update(path='/tmp/outside.md'),
            lambda r: r['fixture_files'].append('tests/missing-fixture.py'),
            lambda r: r['fixture_files'].remove('tests/rejected_authoring_scenario.py'),
            lambda r: r['runtime_tests'].append('test_rejected_authoring.Missing.test_case'),
        )
        for change in changes:
            document = deepcopy(self.document)
            change(document['requirements'][0])
            with self.subTest(change=change), self.assertRaises(ValueError):
                checker.validate_map(ROOT, document, self.inventory)

    def test_duplicate_clauses_fixtures_cases_and_unknown_fields_are_refused(self):
        changes = (
            lambda r: r['clauses'].append(deepcopy(r['clauses'][0])),
            lambda r: r['fixture_files'].append(r['fixture_files'][0]),
            lambda r: r['runtime_tests'].append(r['runtime_tests'][0]),
            lambda r: r.update(passed=True),
            lambda r: r.update(claim=' '),
        )
        for change in changes:
            document = deepcopy(self.document)
            change(document['requirements'][0])
            with self.subTest(change=change), self.assertRaises(ValueError):
                checker.validate_map(ROOT, document, self.inventory)
        for fields in (dict(schema_version=True), dict(schema_version=2), dict(task='G26.1')):
            document = deepcopy(self.document)
            document.update(fields)
            with self.subTest(fields=fields), self.assertRaisesRegex(ValueError, 'identity'):
                checker.validate_map(ROOT, document, self.inventory)

    def test_scope_never_accepts_other_members_or_unexecuted_platform_gates(self):
        changes = (
            lambda d: d['implemented_tasks'].append('26.01'),
            lambda d: d['implemented_tasks'].remove('27.05'),
            lambda d: d['boundaries'].update(not_closed=['07.01']),
            lambda d: d['boundaries'].update(not_closed=['07.01', 'G07.1', 'G27.1']),
            lambda d: d['boundaries'].update(platform_limits=[]),
            lambda d: d['boundaries'].update(deferred_gates=[]),
        )
        for change in changes:
            document = deepcopy(self.document)
            change(document)
            with self.subTest(change=change), self.assertRaises(ValueError):
                checker.validate_map(ROOT, document, self.inventory)
        with self.assertRaisesRegex(ValueError, 'requires actual suite evidence'):
            checker.check_acceptance(ROOT, allow_tracker_progress=True)

    def test_cli_static_report_is_readonly_and_never_overwrites_retained_output(self):
        before = manifest(ROOT)
        with tempfile.TemporaryDirectory(prefix='rejected acceptance cli ') as directory:
            output = Path(directory) / 'report.json'
            argv = ['--root', str(ROOT), '--output', str(output)]
            with redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err:
                self.assertEqual(checker.main(argv), 0)
            self.assertEqual(err.getvalue(), '')
            self.assertEqual(json.loads(out.getvalue()), checker.read_json(output))
            original = output.read_bytes()
            self.assertIsNone(checker.read_json(output)['evidence'])
            with redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err:
                self.assertEqual(checker.main(argv), 1)
            self.assertEqual(out.getvalue(), '')
            self.assertIn('fresh checker output', err.getvalue())
            self.assertEqual(output.read_bytes(), original)
        self.assertEqual(manifest(ROOT), before)

    def test_duplicate_json_fields_refuse_before_discovery_or_output(self):
        with tempfile.TemporaryDirectory(prefix='invalid acceptance json ') as directory:
            root = Path(directory)
            (root / 'map.json').write_text('{"task":"G27.1","task":"G26.1"}', encoding='utf-8')
            output = root / 'report.json'
            with mock.patch.object(checker, 'discover_tests', side_effect=AssertionError('discovery')):
                with redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err:
                    self.assertEqual(checker.main(['--root', str(root), '--map', 'map.json',
                                                   '--output', str(output)]), 1)
            self.assertFalse(output.exists())
            self.assertEqual(out.getvalue(), '')
            self.assertIn('invalid JSON input', err.getvalue())


class RejectedAcceptanceEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        recorder_harness.DispositionFoundationEvidenceTests.setUpClass.__func__(cls)
        with mock.patch.dict(sys.modules):
            cls.inventory = checker.discover_tests(cls.root)

    @classmethod
    def tearDownClass(cls):
        cls.temporary.cleanup()

    def setUp(self):
        self.evidence = self.root / 'verification' / self._testMethodName
        shutil.copytree(self.source, self.evidence)

    def test_actual_small_harness_pass_cannot_substitute_for_complete_product_execution(self):
        result = checker.check_suite(self.root, self.evidence, self.inventory)
        self.assertTrue(result['complete'])
        self.assertEqual(result['counts']['tests'], 2)
        self.assertEqual(result['report_sha256'], digest((self.evidence / 'report.json').read_bytes()))
        with self.assertRaisesRegex(ValueError, 'complete current discovered inventory'):
            checker.check_acceptance(ROOT, suite=self.evidence)

    def test_missing_or_incomplete_suite_never_produces_a_passing_gate_report(self):
        path = self.evidence / 'report.json'
        original = path.read_bytes()
        path.unlink()
        with self.assertRaisesRegex(ValueError, 'missing, nonregular or linked file'):
            checker.check_acceptance(ROOT, suite=self.evidence)
        for fields in (dict(passed=False), dict(complete=False), dict(source_unchanged=False),
                       dict(interrupted=True)):
            document = json.loads(original)
            document.update(fields)
            path.write_text(json.dumps(document), encoding='utf-8')
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                checker.check_acceptance(ROOT, suite=self.evidence)
        with self.assertRaisesRegex(ValueError, 'suite directory is missing'):
            checker.check_acceptance(ROOT, suite=self.evidence / 'missing')

    def test_changed_log_or_process_receipt_cannot_be_hidden_by_passing_counts(self):
        aggregate = checker.read_json(self.evidence / 'report.json')
        receipt = aggregate['runs'][0]
        log = self.evidence / receipt['log']
        original = log.read_bytes()
        log.write_bytes(original + b'\nchanged log\n')
        with self.assertRaisesRegex(ValueError, 'module log changed'):
            checker.check_suite(self.root, self.evidence, self.inventory)
        log.write_bytes(original)
        path = self.evidence / (receipt['module'] + '-process.json')
        bad = deepcopy(receipt)
        bad['exit_code'] = 17
        path.write_text(json.dumps(bad), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'module receipt differs'):
            checker.check_suite(self.root, self.evidence, self.inventory)

    def test_test_and_document_changes_remain_stale_with_tracker_progress_allowance(self):
        for relative in ('tests/fixtures/harness.json', 'docs/contract.md'):
            path = self.root / relative
            original = path.read_bytes()
            try:
                path.write_bytes(original + b'\nchanged input\n')
                with self.subTest(path=relative), self.assertRaisesRegex(ValueError, 'qualified source inputs changed'):
                    checker.check_suite(self.root, self.evidence, self.inventory, allow_tracker_progress=True)
            finally:
                path.write_bytes(original)
        self.assertTrue(checker.check_suite(self.root, self.evidence, self.inventory)['complete'])

    def test_tracker_progress_is_reported_not_silently_treated_as_unchanged_or_verified_history(self):
        path = self.root / 'TASKS.md'
        original = path.read_bytes()
        try:
            path.write_bytes(original + b'\nNative progress needs separate verification.\n')
            with self.assertRaisesRegex(ValueError, 'qualified source inputs changed'):
                checker.check_suite(self.root, self.evidence, self.inventory)
            result = checker.check_suite(self.root, self.evidence, self.inventory, allow_tracker_progress=True)
            self.assertTrue(result['complete'])
            self.assertEqual(result['changed_tracker_inputs'], ['TASKS.md'])
            self.assertTrue(result['allow_tracker_progress'])
            self.assertNotIn('history_verified', result)
        finally:
            path.write_bytes(original)


if __name__ == '__main__':
    unittest.main()
