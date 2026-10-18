"""27.05 connected lifecycle scenario from source, with and without provider guards."""
from pathlib import Path
import sys
import tempfile
import unittest

from planning_lifecycle_scenario import FINAL_REJECTED, FINAL_REVIEW, run_scenario

SOURCE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SOURCE / 'scripts'))
from release_support import clean_environment

PHASES = ['captured-off-plan', 'planned-move-recovered', 'withdrawn-to-review', 'explicit-rejections',
          'reconsidered-to-review', 'fresh-planning', 'completed-delivery', 'historical-inspection']
REFUSALS = ['interrupted-move-is-not-readable-success', 'dependent-commitment-must-be-named',
            'mixed-joint-unit', 'closed-gate-needs-explicit-reopen', 'review-is-not-execution',
            'rejection-is-not-execution', 'edit-cannot-change-disposition',
            'concurrent-edit-invalidates-held-writer', 'fresh-plan-needs-placement',
            'obsolete-withdrawal-key-cannot-overwrite', 'archived-identity-is-reserved']


def qualified(case, report):
    case.assertTrue(report['passed'])
    case.assertEqual([p['name'] for p in report['phases']], PHASES)
    case.assertEqual([r['name'] for r in report['refusals']], REFUSALS)
    case.assertEqual([d['name'] for d in report['differential']],
                     ['all-planned-baseline', 'mixed-inventory-does-not-change-delivery', 'after-recovered-move'])
    case.assertTrue(all(d['reference'] == d['mixed'] for d in report['differential']))
    case.assertEqual(report['completed'], ['02.03', '02.04', '02.02', '02.01', 'G02.1', '03.01', '03.02'])
    case.assertEqual((report['final_review'], report['final_rejected']), (FINAL_REVIEW, FINAL_REJECTED))
    case.assertEqual(report['decision_count'], 10)
    for key in ('provider_guard_control', 'history_preserved', 'recovered_exactly_once',
                'no_resurrection', 'every_direction'):
        case.assertTrue(report[key], key)
    # Exactly one SIGKILLed writer and one stale concurrent writer; every other refusal exits 2.
    codes = [r['exit_code'] for r in report['commands']]
    case.assertEqual(codes.count(-9), 1)
    case.assertEqual(codes.count(2), len(REFUSALS))
    case.assertGreaterEqual(len(codes), 110)


class PlanningLifecycleQualificationTests(unittest.TestCase):
    def test_connected_lifecycle_from_source(self):
        with tempfile.TemporaryDirectory(prefix='qt 27.05 source ') as directory:
            report = run_scenario([sys.executable, '-m', 'queuetie'], sys.executable,
                                  Path(directory) / 'qualification',
                                  env=dict(clean_environment(), PYTHONPATH=str(SOURCE / 'src')))
            qualified(self, report)
            self.assertFalse(report['guarded_cli'])
            self.assertEqual(Path(report['operation_origin']), SOURCE / 'src/queuetie/commitments.py')
            self.assertEqual(Path(report['move_origin']), SOURCE / 'src/queuetie/sequence_transfer_operations.py')

    def test_every_lifecycle_command_under_positive_provider_guards(self):
        with tempfile.TemporaryDirectory(prefix='qt 27.05 guarded ') as directory:
            report = run_scenario([sys.executable, '-m', 'queuetie'], sys.executable,
                                  Path(directory) / 'qualification', guarded=True,
                                  env=dict(clean_environment(), PYTHONPATH=str(SOURCE / 'src')))
            qualified(self, report)
            self.assertTrue(report['guarded_cli'])


if __name__ == '__main__':
    unittest.main()
