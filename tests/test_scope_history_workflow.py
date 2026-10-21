"""38.05: the maintained scope-history example and connected CLI scenario from source."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

from scope_history_scenario import run_scenario

SOURCE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SOURCE / 'scripts'))
from release_support import clean_environment

EXAMPLE_PHASES = ['observation-start', 'baseline-recorded', 'report-since-baseline', 'daily-series',
                  'baseline-retired']
PHASES = ['maintained-public-api-example', 'cli-api-parity-read-only', 'interrupted-publication-caught-up',
          'interrupted-baseline-retried', 'legacy-adoption']


def qualified(case, result):
    case.assertTrue(result['passed'])
    case.assertEqual(result['example_result']['phases'], EXAMPLE_PHASES)
    case.assertEqual(result['phases'], PHASES)
    case.assertEqual(sum(c['exit_code'] == 2 for c in result['commands']), 1)  # the pre-observation refusal
    case.assertGreater(result['adopted_completed_before_observation'], 0)


class ScopeHistoryWorkflowTests(unittest.TestCase):
    def test_source_scope_history_example_and_cli(self):
        with tempfile.TemporaryDirectory(prefix='qt scope history source ') as folder:
            result = run_scenario(sys.executable, Path(folder).resolve() / 'workflow',
                                  env=dict(clean_environment(), PYTHONPATH=str(SOURCE / 'src')))
            qualified(self, result)
            self.assertTrue(all(Path(p).is_relative_to(SOURCE / 'src') for p in result['origins'].values()))
            print('scope-history-workflow-source: ' + json.dumps(result), flush=True)


if __name__ == '__main__':
    unittest.main()
