"""Production command boundaries for graph, forecast, inventory and context repairs."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from hardening_scenario import run_scenario

SOURCE=Path(__file__).resolve().parents[1]
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


class HardeningIntegrationTests(unittest.TestCase):
    def test_source_cli_deep_import_and_read_only_queries(self):
        with tempfile.TemporaryDirectory(prefix='queuetie hardening CLI ') as tmp:
            result=run_scenario([sys.executable,'-m','queuetie'],Path(tmp)/'project',
                                env=dict(os.environ,PYTHONPATH=str(SOURCE/'src')))
            self.assertTrue(result['passed'])

    def test_fresh_wrapper_deep_import_and_read_only_queries(self):
        sys.path.insert(0,str(SOURCE/'scripts'))
        from release_support import copy_sources, clean_environment
        with tempfile.TemporaryDirectory(prefix='queuetie hardening wrapper ') as tmp:
            source=Path(tmp)/'source with spaces'
            copy_sources(SOURCE,source)
            result=run_scenario([source/'queuetie'],Path(tmp)/'project',
                                env=clean_environment(python=sys.executable))
            self.assertTrue(result['passed'])
            self.assertTrue((source/'.venv/.queuetie-bootstrap.json').is_file())
