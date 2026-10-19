"""28.02 actual paired source CLI/API workflow and import provenance."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

from python_api_scenario import run_scenario

SOURCE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SOURCE / 'scripts'))
from release_support import clean_environment


class PythonApiWorkflowTests(unittest.TestCase):
    def test_source_native_and_supported_api_workflows_preserve_acceptance(self):
        with tempfile.TemporaryDirectory(prefix='qt API source workflow ') as folder:
            result = run_scenario(sys.executable, Path(folder).resolve() / 'paired',
                                  env=dict(clean_environment(), PYTHONPATH=str(SOURCE / 'src')))
            self.assertTrue(result['passed'])
            self.assertEqual(len(result['phases']), 4)
            self.assertEqual(Path(result['api_origin']), SOURCE / 'src/queuetie/api.py')
            print('python-api-workflow: ' + json.dumps(result), flush=True)
