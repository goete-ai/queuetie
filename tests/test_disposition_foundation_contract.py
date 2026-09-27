"""Checked coverage ownership and actual recorder binding, not a second product audit.

The miniature evidence project below is only a checker harness. Its two real
unittests are executed by the unchanged maintained recorder; no passing cases,
timestamps or process outcomes are fabricated as qualification evidence.
"""
from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import check_planning_foundations as checker
from release_support import clean_environment, digest, manifest


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')


class DispositionFoundationContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.document = json.loads((ROOT / checker.DEFAULT_MAP).read_text())
        cls.inventory = checker.discover_tests(ROOT)

    def test_shipped_map_resolves_real_dynamic_tests_and_never_claims_static_execution(self):
        before = manifest(ROOT)
        with mock.patch.object(unittest.TestCase, 'run', side_effect=AssertionError('discovery executed a case')):
            result = checker.check_contract(ROOT)
        self.assertTrue(result['map_valid'])
        self.assertIsNone(result['evidence'])
        self.assertNotIn('passed', result)
        self.assertEqual(manifest(ROOT), before)
        self.assertEqual({owner for row in result['requirements'] if row['scope'] == 'foundation'
                          for owner in row['owners']}, checker.TASKS)
        self.assertEqual({area for row in result['requirements'] if row['scope'] == 'foundation'
                          for area in row['areas']}, checker.AREAS)
        deferred = [row for row in result['requirements'] if row['scope'] == 'specification-only']
        self.assertTrue(deferred)
        self.assertTrue(all(not row['runtime_tests'] for row in deferred))
        self.assertTrue(any('TransitionFixtures.test_planned_to_rejected' in name
                            for row in result['requirements'] for name in row['contract_tests']))
        self.assertTrue(any('DispositionTransitionFixtures.test_fixture_planned_to_rejected' in name
                            for row in result['requirements'] for name in row['runtime_tests']))

    def test_missing_clauses_fixtures_test_identities_and_paths_fail_closed(self):
        changes = (
            lambda row: row['clauses'][0].update(heading='## Missing contract clause'),
            lambda row: row['fixtures'][0]['ids'].append('missing-fixture-case'),
            lambda row: row['fixtures'][0].update(pointer='/missing'),
            lambda row: row['runtime_tests'].append('test_disposition_storage.Missing.test_case'),
            lambda row: row['clauses'][0].update(path='../outside.md'),
            lambda row: row['fixtures'][0].update(path='/tmp/outside.json'),
        )
        for change in changes:
            document = deepcopy(self.document)
            change(document['requirements'][0])
            with self.subTest(change=change), self.assertRaises(ValueError):
                checker.validate_map(ROOT, document, self.inventory)

    def test_removed_coverage_and_oracle_relabeling_cannot_qualify_runtime(self):
        document = deepcopy(self.document)
        for row in document['requirements']:
            row['areas'] = [area for area in row['areas'] if area != 'history']
        with self.assertRaisesRegex(ValueError, 'omits required areas.*history'):
            checker.validate_map(ROOT, document, self.inventory)
        document = deepcopy(self.document)
        row = document['requirements'][0]
        row['runtime_tests'] = row['contract_tests'][:1]
        with self.assertRaisesRegex(ValueError, 'oracle cannot prove runtime'):
            checker.validate_map(ROOT, document, self.inventory)
        document = deepcopy(self.document)
        future = next(row for row in document['requirements'] if row['scope'] == 'specification-only')
        future['runtime_tests'] = self.document['requirements'][0]['runtime_tests'][:1]
        with self.assertRaisesRegex(ValueError, 'specification-only work cannot claim runtime'):
            checker.validate_map(ROOT, document, self.inventory)


class DispositionFoundationEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory(prefix='planning evidence checker ')
        cls.root = Path(cls.temporary.name)
        for name in ('src', 'scripts', 'tests', 'docs', 'verification'):
            (cls.root / name).mkdir()
        for name in ('test.py', 'release_support.py', 'check_planning_foundations.py'):
            shutil.copy2(ROOT / 'scripts' / name, cls.root / 'scripts' / name)
        (cls.root / 'docs/contract.md').write_text('# Recorder harness\n\n## One fixture\n\nPlanning is independent of completion.\n')
        (cls.root / 'TASKS.md').write_text('# Recorder harness, not product qualification\n')
        write_json(cls.root / 'tests/fixtures/harness.json', {'cases': [
            {'id': 'independent-axes', 'values': ['planned', 'unplanned', 'rejected'], 'completion': False}]})
        module = 'test_foundation_evidence_witness'
        (cls.root / 'tests' / (module + '.py')).write_text('''from pathlib import Path
import json
import unittest

class ActualRecorderWitness(unittest.TestCase):
    def test_exact_fixture_vocabulary(self):
        data = json.loads((Path(__file__).parent / 'fixtures/harness.json').read_text())
        self.assertEqual(data['cases'][0]['values'], ['planned', 'unplanned', 'rejected'])

    def test_fixture_does_not_claim_completion(self):
        data = json.loads((Path(__file__).parent / 'fixtures/harness.json').read_text())
        self.assertIs(data['cases'][0]['completion'], False)
''')
        cls.runtime_ids = [module + '.ActualRecorderWitness.test_exact_fixture_vocabulary',
                           module + '.ActualRecorderWitness.test_fixture_does_not_claim_completion']
        write_json(cls.root / checker.DEFAULT_MAP, dict(
            schema_version=1, task='24.06', implemented_tasks=sorted(checker.TASKS),
            boundaries=dict(deferred_owners=['25', '26', '27'], platform_limits=['Checker harness only.']),
            requirements=[dict(id='actual-recorder-harness', scope='foundation',
                owners=sorted(checker.TASKS), areas=sorted(checker.AREAS),
                claim='A miniature checker harness, never product qualification evidence.',
                clauses=[dict(path='docs/contract.md', heading='## One fixture')],
                fixtures=[dict(path='tests/fixtures/harness.json', pointer='/cases', ids=['independent-axes'])],
                contract_tests=[], runtime_tests=cls.runtime_ids, deferred_to=[])]))
        (cls.root / 'scripts/record_harness.py').write_text('''from pathlib import Path
import sys
import unittest
import test as recorder

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'tests'))
suite = unittest.TestLoader().discover(str(root / 'tests'))
report = recorder.run_suite(suite)
report['module'] = 'test_foundation_evidence_witness'
recorder.write_report(root / 'verification/actual/test_foundation_evidence_witness.json', report)
raise SystemExit(0 if report['complete'] else 1)
''')
        cls.source = cls.root / 'verification/actual'
        cls.source.mkdir()
        before = manifest(cls.root)
        with mock.patch.dict(sys.modules):
            inventory = checker.discover_tests(cls.root)
        write_json(cls.source / 'plan.json', dict(expected=sorted(inventory), modules=[module], counts={module: 2}))
        write_json(cls.source / 'qualified-inputs.json', before)
        argv = [sys.executable, '-B', str(cls.root / 'scripts/record_harness.py')]
        log = cls.source / (module + '.log')
        with log.open('x') as stream:
            process = subprocess.run(argv, cwd=cls.root, env=clean_environment(python=sys.executable),
                                     stdout=stream, stderr=subprocess.STDOUT, timeout=30)
        if process.returncode != 0:
            raise AssertionError(log.read_text())
        actual = json.loads((cls.source / (module + '.json')).read_text())
        receipt = dict(module=module, argv=argv, exit_code=process.returncode, outcome='exited',
                       report=module + '.json', report_present=(cls.source / (module + '.json')).is_file(),
                       log=log.name, log_sha256=digest(log.read_bytes()))
        write_json(cls.source / (module + '-process.json'), receipt)
        aggregate = deepcopy(actual)
        aggregate.update(runs=[receipt], interrupted=False,
            exact_case_accounting=sorted(case['id'] for case in actual['cases']) == sorted(inventory),
            source_unchanged=before == manifest(cls.root))
        write_json(cls.source / 'report.json', aggregate)

    @classmethod
    def tearDownClass(cls):
        cls.temporary.cleanup()

    def setUp(self):
        self.evidence = self.root / 'verification' / self._testMethodName
        shutil.copytree(self.source, self.evidence)

    def check(self, **kwargs):
        with mock.patch.dict(sys.modules):
            return checker.check_contract(self.root, suite=self.evidence, **kwargs)

    def update(self, name, mutate):
        path = self.evidence / name
        value = json.loads(path.read_text())
        mutate(value)
        write_json(path, value)

    def test_actual_complete_recorder_execution_binds_exact_cases_and_input_hashes(self):
        result = self.check()
        self.assertTrue(result['map_valid'])
        self.assertTrue(result['evidence']['complete'])
        self.assertEqual(result['evidence']['counts']['tests'], 2)
        self.assertEqual(result['evidence']['changed_tracker_inputs'], [])
        self.assertEqual(result['evidence']['report_sha256'], digest((self.evidence / 'report.json').read_bytes()))
        self.assertEqual(result['requirements'][0]['passed_runtime_tests'], self.runtime_ids)
        self.assertEqual(result['inputs_sha256'][checker.DEFAULT_MAP],
                         digest((self.root / checker.DEFAULT_MAP).read_bytes()))

    def test_focused_or_duplicate_accounting_and_false_success_flags_are_rejected(self):
        for mutation in (
            lambda value: value['cases'].pop(),
            lambda value: value['cases'].__setitem__(1, deepcopy(value['cases'][0])),
            lambda value: value['cases'][0].update(outcome='skipped'),
            lambda value: value.update(complete=False),
            lambda value: value.update(source_unchanged=False),
        ):
            shutil.copy2(self.source / 'report.json', self.evidence / 'report.json')
            self.update('report.json', mutation)
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                self.check()

    def test_full_discovery_and_module_process_log_bindings_are_mandatory(self):
        self.update('plan.json', lambda value: value['expected'].pop())
        with self.assertRaisesRegex(ValueError, 'complete current discovered inventory'):
            self.check()
        shutil.copy2(self.source / 'plan.json', self.evidence / 'plan.json')
        module = 'test_foundation_evidence_witness'
        self.update(module + '-process.json', lambda value: value.update(exit_code=9))
        with self.assertRaisesRegex(ValueError, 'module receipt differs'):
            self.check()
        shutil.copy2(self.source / (module + '-process.json'), self.evidence / (module + '-process.json'))
        (self.evidence / (module + '.log')).write_text('Replacement output is not the recorded execution.\n')
        with self.assertRaisesRegex(ValueError, 'module log changed'):
            self.check()

    def test_current_fixture_bytes_and_modes_are_bound_even_with_tracker_allowance(self):
        path = self.root / 'tests/fixtures/harness.json'
        original, mode = path.read_bytes(), path.stat().st_mode & 0o777
        try:
            path.write_bytes(original + b'\n')
            with self.assertRaisesRegex(ValueError, 'qualified source inputs changed'):
                self.check(allow_tracker_progress=True)
            path.write_bytes(original)
            path.chmod(mode ^ 0o100)
            with self.assertRaisesRegex(ValueError, 'qualified source inputs changed'):
                self.check(allow_tracker_progress=True)
        finally:
            path.write_bytes(original)
            path.chmod(mode)
        self.assertTrue(self.check()['evidence']['complete'])

    def test_tracker_progress_is_explicit_bounded_and_does_not_cover_new_source_files(self):
        path = self.root / 'TASKS.md'
        original = path.read_bytes()
        added = self.root / 'src/unqualified.py'
        try:
            path.write_bytes(original + b'Native task progress belongs to separate preservation checks.\n')
            with self.assertRaisesRegex(ValueError, 'qualified source inputs changed'):
                self.check()
            result = self.check(allow_tracker_progress=True)
            self.assertTrue(result['evidence']['allow_tracker_progress'])
            self.assertEqual(result['evidence']['changed_tracker_inputs'], ['TASKS.md'])
            added.write_text('NEW_UNQUALIFIED_INPUT = True\n')
            with self.assertRaisesRegex(ValueError, 'qualified source membership changed'):
                self.check(allow_tracker_progress=True)
        finally:
            path.write_bytes(original)
            added.unlink(missing_ok=True)

    def test_duplicate_json_and_linked_evidence_cannot_bypass_resolved_inputs(self):
        path = self.evidence / 'report.json'
        original = path.read_bytes()
        path.write_bytes(original.rstrip()[:-1] + b', "passed": true}\n')
        with self.assertRaisesRegex(ValueError, 'invalid JSON input'):
            self.check()
        path.unlink()
        path.symlink_to(self.source / 'report.json')
        with self.assertRaisesRegex(ValueError, 'linked file'):
            self.check()


if __name__ == '__main__':
    unittest.main()
