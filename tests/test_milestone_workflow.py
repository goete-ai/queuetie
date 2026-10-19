"""31.05 connected source workflow; the installed row reuses the same scenario."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

from milestone_workflow_scenario import run_scenario

SOURCE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SOURCE / 'scripts'))
from release_support import clean_environment


def qualified(case, report):
    case.assertTrue(report['passed'])
    case.assertEqual(len(report['phases']), 7)
    case.assertEqual(report['transfers'], 3)
    case.assertTrue(report['legacy']['passed'])
    case.assertGreater(report['legacy']['tests'], 25)
    case.assertTrue(any(r['exit_code'] == 2 for r in report['native_commands']))
    print('milestone-workflow: ' + json.dumps(report, ensure_ascii=True), flush=True)


class MilestoneWorkflowTests(unittest.TestCase):
    def test_source_cli_and_callable_connected_delivery(self):
        with tempfile.TemporaryDirectory(prefix='qt 31.05 source ') as folder:
            report = run_scenario([sys.executable, '-m', 'queuetie'], sys.executable,
                                  Path(folder) / 'qualification',
                                  env=dict(clean_environment(), PYTHONPATH=str(SOURCE / 'src')))
            qualified(self, report)
            self.assertEqual(Path(report['origin']), SOURCE / 'src/queuetie/milestone_reorganization.py')
