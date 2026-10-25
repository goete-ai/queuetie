"""Source and fresh-wrapper acceptance; DistributionTests repeats the wheel row."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from model_publication_scenario import run_scenario

SOURCE = Path(__file__).resolve().parents[1]
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


class ModelPublicationIntegrationTests(unittest.TestCase):
    def test_source_cli_model_publication(self):
        with tempfile.TemporaryDirectory(prefix='queuetie publication source ') as directory:
            result = run_scenario([sys.executable, '-m', 'queuetie'], Path(directory)/'project',
                                  env=dict(os.environ, PYTHONPATH=str(SOURCE/'src')))
            self.assertTrue(result['passed'])
            self.assertTrue(result['provider_guard_active'])

    def test_fresh_wrapper_model_publication(self):
        sys.path.insert(0, str(SOURCE/'scripts'))
        from release_support import FIRST_LAUNCH_TIMEOUT, copy_sources, clean_environment
        with tempfile.TemporaryDirectory(prefix='queuetie publication wrapper ') as directory:
            root = Path(directory);source = root/'source with spaces'
            copy_sources(SOURCE, source)
            # The first command is the fresh launcher's first run (44.08).
            result = run_scenario([source/'queuetie'], root/'project', env=clean_environment(python=sys.executable),
                                  startup_directory=source/'src', first_timeout=FIRST_LAUNCH_TIMEOUT)
            self.assertTrue(result['passed'])
            self.assertTrue((source/'.venv/.queuetie-bootstrap.json').exists())
