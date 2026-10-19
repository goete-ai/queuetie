"""29.01 source execution of the same CLI/Python workflow as installed use."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from incremental_labels_scenario import run_scenario

SOURCE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(SOURCE/'scripts'))
from release_support import clean_environment


class IncrementalLabelsWorkflowTests(unittest.TestCase):
    def test_source_cli_and_python_label_deltas(self):
        with tempfile.TemporaryDirectory(prefix='qt source label deltas ') as folder:
            result=run_scenario(sys.executable,Path(folder).resolve()/'project',
                env=dict(clean_environment(),PYTHONPATH=str(SOURCE/'src')))
            self.assertTrue(result['passed']);self.assertEqual(len(result['phases']),5)
            self.assertTrue(all(Path(p).is_relative_to(SOURCE/'src') for p in result['origins'].values()))
            print('incremental-labels-source: '+json.dumps(result),flush=True)
