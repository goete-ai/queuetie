"""24.02 real command workflow; installed-wheel coverage lives in distribution tests."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from disposition_storage_scenario import run_scenario

SOURCE=Path(__file__).resolve().parents[1]
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


class DispositionStorageIntegrationTests(unittest.TestCase):
    def test_source_cli_storage_workflow(self):
        with tempfile.TemporaryDirectory(prefix='qt disposition source ') as directory:
            report=run_scenario([sys.executable,'-m','queuetie'],Path(directory)/'project',
                                env=dict(os.environ,PYTHONPATH=str(SOURCE/'src')))
            self.assertTrue(report['passed'])
            self.assertTrue(report['captured_disposition_history'])
            self.assertTrue(report['malformed_input_publishes_nothing'])

    def test_fresh_bash_wrapper_storage_workflow_and_reuse(self):
        sys.path.insert(0,str(SOURCE/'scripts'))
        from release_support import copy_sources,clean_environment
        with tempfile.TemporaryDirectory(prefix='qt disposition wrapper ') as directory:
            root=Path(directory);source=root/'source with spaces'
            copy_sources(SOURCE,source)
            env=clean_environment(python=sys.executable)
            report=run_scenario([source/'queuetie'],root/'project',env=env)
            self.assertTrue(report['passed'])
            marker=source/'.venv/.queuetie-bootstrap.json'
            self.assertTrue(marker.is_file())
            stamp=(marker.read_bytes(),marker.stat().st_mtime_ns)
            reused=subprocess.run([str(source/'queuetie'),'--version'],env=env,text=True,
                                  capture_output=True,timeout=90)
            self.assertEqual(reused.returncode,0,reused.stderr)
            self.assertEqual((marker.read_bytes(),marker.stat().st_mtime_ns),stamp)
