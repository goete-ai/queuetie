"""Source and fresh-wrapper rows; sdist-built wheel is tested by DistributionTests."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from model_lifecycle_scenario import run_scenario

SOURCE = Path(__file__).resolve().parents[1]
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


class ModelLifecycleIntegrationTests(unittest.TestCase):
    def test_source_cli_model_lifecycle(self):
        with tempfile.TemporaryDirectory(prefix='queuetie model lifecycle source ') as directory:
            result = run_scenario([sys.executable, '-m', 'queuetie'], Path(directory) / 'project',
                                  env=dict(os.environ, PYTHONPATH=str(SOURCE / 'src')))
            self.assertTrue(result['passed'])
            self.assertTrue(result['provider_guard_active'])
            self.assertTrue(result['archive_receipt_conflict_no_writes'])

    def test_fresh_wrapper_model_lifecycle(self):
        sys.path.insert(0, str(SOURCE / 'scripts'))
        from release_support import copy_sources, clean_environment
        with tempfile.TemporaryDirectory(prefix='queuetie model lifecycle wrapper ') as directory:
            root = Path(directory)
            source = root / 'source with spaces'
            copy_sources(SOURCE, source)
            result = run_scenario([source / 'queuetie'], root / 'project',
                                  env=clean_environment(python=sys.executable), startup_directory=source / 'src')
            self.assertTrue(result['passed'])
            self.assertTrue(result['provider_guard_active'])
            self.assertTrue((source / '.venv/.queuetie-bootstrap.json').is_file())
