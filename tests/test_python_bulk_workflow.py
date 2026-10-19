"""28.05 public example, CLI parity and real competing writers from source."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

from python_bulk_scenario import run_scenario

SOURCE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SOURCE / 'scripts'))
from release_support import clean_environment


class PythonBulkWorkflowTests(unittest.TestCase):
    def test_source_example_reports_concurrency_and_recovery(self):
        with tempfile.TemporaryDirectory(prefix='qt bulk source ') as folder:
            result = run_scenario(sys.executable, Path(folder).resolve() / 'workflow',
                                  env=dict(clean_environment(), PYTHONPATH=str(SOURCE / 'src')))
            self.assertTrue(result['passed'])
            self.assertEqual(result['api_version'], 1)
            self.assertEqual(len(result['example_phases']), 6)
            self.assertEqual(Path(result['api_origin']), SOURCE / 'src/queuetie/api.py')
            self.assertTrue(all(Path(path).is_relative_to(SOURCE / 'src') for path in result['origins'].values()))
            print('python-bulk-source: '+json.dumps(result), flush=True)
