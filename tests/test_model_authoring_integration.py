"""Real 13.03 authoring commands through source and a fresh offline wrapper."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from model_authoring_scenario import run_scenario

SOURCE=Path(__file__).resolve().parents[1]
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


class ModelAuthoringIntegrationTests(unittest.TestCase):
    def test_source_cli_model_authoring(self):
        with tempfile.TemporaryDirectory(prefix='queuetie model authoring source ') as directory:
            report=run_scenario([sys.executable,'-m','queuetie'],Path(directory)/'project',
                                env=dict(os.environ,PYTHONPATH=str(SOURCE/'src')))
            self.assertTrue(report['passed'])
            self.assertTrue(report['batch_invalid_target_no_partial_publication'])

    def test_fresh_bash_wrapper_model_authoring(self):
        sys.path.insert(0,str(SOURCE/'scripts'))
        from release_support import copy_sources, clean_environment
        with tempfile.TemporaryDirectory(prefix='queuetie model authoring wrapper ') as directory:
            root=Path(directory);source=root/'source with spaces';copy_sources(SOURCE,source)
            report=run_scenario([source/'queuetie'],root/'project',env=clean_environment(python=sys.executable))
            self.assertTrue(report['passed'])
            self.assertTrue((source/'.venv/.queuetie-bootstrap.json').is_file())
