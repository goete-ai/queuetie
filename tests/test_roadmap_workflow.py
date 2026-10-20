"""40.03: the maintained roadmap example, CLI and generated views from source."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

from roadmap_workflow_scenario import run_scenario

SOURCE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SOURCE / 'scripts'))
from release_support import clean_environment

PHASES = ['release-milestone-member-tree', 'display-order-implies-no-dependency',
          'implementation-separate-from-acceptance', 'changed-accepted-scope', 'filters-and-bounds',
          'generated-view-current']


def qualified(case, result):
    case.assertTrue(result['passed'])
    case.assertEqual(result['example_result']['phases'], PHASES)
    case.assertEqual(len(result['phases']), 4)
    case.assertEqual(sum(c['exit_code'] == 2 for c in result['commands']), 4)  # three refusals and one stale check


class RoadmapWorkflowTests(unittest.TestCase):
    def test_source_roadmap_example_cli_and_generated_views(self):
        with tempfile.TemporaryDirectory(prefix='qt roadmap workflow source ') as folder:
            result = run_scenario(sys.executable, Path(folder).resolve() / 'workflow',
                                  env=dict(clean_environment(), PYTHONPATH=str(SOURCE / 'src')))
            qualified(self, result)
            self.assertTrue(all(Path(p).is_relative_to(SOURCE / 'src') for p in result['origins'].values()))
            print('roadmap-workflow-source: ' + json.dumps(result), flush=True)


if __name__ == '__main__':
    unittest.main()
