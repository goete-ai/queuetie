"""Exercise Group09 fixes outside implementation APIs, including actual venv bootstrap."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from input_integrity_scenario import run_scenario

ROOT=Path(__file__).resolve().parents[1]
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


class InputIntegrityIntegrationTests(unittest.TestCase):
    def test_source_cli(self):
        with tempfile.TemporaryDirectory(prefix='queuetie input integrity ') as tmp:
            self.assertTrue(run_scenario([sys.executable,'-m','queuetie'],Path(tmp)/'project',
                env=dict(os.environ,PYTHONPATH=str(ROOT/'src')))['passed'])

    def test_fresh_wrapper(self):
        sys.path.insert(0,str(ROOT/'scripts'))
        from release_support import copy_sources,clean_environment
        with tempfile.TemporaryDirectory(prefix='queuetie input wrapper ') as tmp:
            source=Path(tmp)/'source with spaces';copy_sources(ROOT,source)
            self.assertTrue(run_scenario([source/'queuetie'],Path(tmp)/'project',
                env=clean_environment(python=sys.executable))['passed'])
            self.assertTrue((source/'.venv/.queuetie-bootstrap.json').is_file())
