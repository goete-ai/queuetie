"""13.02 real source/launcher commands; installed-wheel row lives in distribution tests."""
import os
from pathlib import Path
import sys
import tempfile
import unittest

from model_override_storage_scenario import run_scenario

SOURCE = Path(__file__).resolve().parents[1]
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


class ModelOverrideStorageIntegrationTests(unittest.TestCase):
    def test_source_cli_native_storage_workflow(self):
        with tempfile.TemporaryDirectory(prefix='queuetie model storage source ') as directory:
            report = run_scenario([sys.executable, '-m', 'queuetie'], Path(directory) / 'project',
                                  env=dict(os.environ, PYTHONPATH=str(SOURCE / 'src')))
            self.assertTrue(report['passed'])
            self.assertTrue(report['malformed_input_publishes_nothing'])

    def test_fresh_bash_wrapper_native_storage_workflow(self):
        sys.path.insert(0, str(SOURCE / 'scripts'))
        from release_support import copy_sources, clean_environment
        with tempfile.TemporaryDirectory(prefix='queuetie model storage wrapper ') as directory:
            root = Path(directory)
            source = root / 'source with spaces'
            copy_sources(SOURCE, source)
            report = run_scenario([source / 'queuetie'], root / 'project',
                                  env=clean_environment(python=sys.executable))
            self.assertTrue(report['passed'])
            self.assertTrue((source / '.venv/.queuetie-bootstrap.json').is_file())
