"""Run the installed-package batch scenario through source CLI as well."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from batch_scenario import run_scenario


class BatchIntegrationTests(unittest.TestCase):
    def test_public_batch_workflow_preserves_history_and_explicit_lifecycle_decisions(self):
        source = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory(prefix='queuetie batch integration ') as directory:
            report = run_scenario([sys.executable, '-m', 'queuetie'], Path(directory) / 'project',
                                  env=dict(os.environ, PYTHONPATH=str(source / 'src')))
        self.assertTrue(report['passed'])
        self.assertTrue(report['notes_and_completion_evidence_preserved'])
        self.assertTrue(report['whole_request_validation'])


if __name__ == '__main__':
    unittest.main()
