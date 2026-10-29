"""27.05 requirement map: every clause names real tests, and a suite is required to claim passing."""
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import check_planning_lifecycle as checker
from release_support import digest, manifest
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


class PlanningLifecycleAcceptanceMapTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.document = checker.read_json(ROOT / checker.DEFAULT_MAP)
        cls.inventory = checker.discover_tests(ROOT)

    def refused(self, mutate, message):
        document = deepcopy(self.document)
        mutate(document)
        with self.assertRaisesRegex(ValueError, message):
            checker.validate_map(document, self.inventory)

    def row(self, document, ident):
        return next(row for row in document['requirements'] if row['id'] == ident)

    def test_static_map_resolves_every_clause_without_running_or_claiming_passing_tests(self):
        before = manifest(ROOT)
        with mock.patch.object(unittest.TestCase, 'run', side_effect=AssertionError('executed a test')):
            result = checker.check_acceptance(ROOT)
        self.assertTrue(result['map_valid'])
        self.assertIsNone(result['evidence'])
        self.assertEqual([row['id'] for row in result['requirements']], list(checker.REQUIREMENTS))
        self.assertTrue(all('passed_tests' not in row for row in result['requirements']))
        self.assertIn('G27.1', result['boundaries']['not_closed'])
        self.assertEqual(result['inputs_sha256'][checker.DEFAULT_MAP], digest((ROOT / checker.DEFAULT_MAP).read_bytes()))
        self.assertEqual(manifest(ROOT), before)

    def test_missing_renamed_or_unconnected_evidence_is_refused(self):
        self.refused(lambda d: self.row(d, 'review-versus-rejected')['tests'].append('test_missing.Case.test_gone'),
                     'missing exact test identity')
        self.refused(lambda d: self.row(d, 'identity-and-evidence')['tests'].remove(checker.SOURCE),
                     'must name the connected scenario')
        self.refused(lambda d: self.row(d, 'installation-modes')['tests'].pop(), 'modes are all required')
        self.refused(lambda d: self.row(d, 'provider-free').update(tests=[checker.SOURCE]), 'positive-control')
        self.refused(lambda d: d['requirements'].pop(), 'exactly the 27.05 acceptance clauses')
        self.refused(lambda d: d['requirements'].reverse(), 'exactly the 27.05 acceptance clauses')
        self.refused(lambda d: self.row(d, 'connected-workflow').update(extra=True), 'unexpected requirement fields')
        self.refused(lambda d: d['boundaries'].update(closes=['27.05', 'G27.1']), 'may only qualify 27.05')
        self.refused(lambda d: d['boundaries'].update(not_closed=['G27.1']), 'must stay explicitly open')
        self.refused(lambda d: d.update(task='G27.1'), 'unsupported acceptance-map identity')

    def test_tracker_allowance_and_absent_suite_cannot_claim_execution(self):
        with self.assertRaisesRegex(ValueError, 'requires actual suite evidence'):
            checker.check_acceptance(ROOT, allow_tracker_progress=True)
        with tempfile.TemporaryDirectory() as directory, self.assertRaises(ValueError):
            checker.check_acceptance(ROOT, suite=Path(directory) / 'absent')
        with tempfile.TemporaryDirectory() as directory, self.assertRaises(ValueError):
            checker.check_acceptance(ROOT, suite=Path(directory))


if __name__ == '__main__':
    unittest.main()
