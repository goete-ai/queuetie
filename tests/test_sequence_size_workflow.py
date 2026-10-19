"""30.03 maintained sequence policy example with actual source CLI/Python."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

from sequence_size_scenario import run_scenario

SOURCE = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(SOURCE/'scripts'))
from release_support import clean_environment


class SequenceSizeWorkflowTests(unittest.TestCase):
    def test_source_example_cli_api_scheduling_and_recovery(self):
        with tempfile.TemporaryDirectory(prefix='qt size workflow source ') as folder:
            result = run_scenario(sys.executable,Path(folder).resolve()/'workflow',
                env=dict(clean_environment(),PYTHONPATH=str(SOURCE/'src')))
            self.assertTrue(result['passed'])
            self.assertEqual(len(result['phases']),5)
            self.assertEqual(len(result['example_result']['phases']),6)
            self.assertTrue(result['example_result']['acceptance_pending'])
            self.assertTrue(all(Path(p).is_relative_to(SOURCE/'src') for p in result['origins'].values()))
            print('sequence-size-source: '+json.dumps(result),flush=True)
