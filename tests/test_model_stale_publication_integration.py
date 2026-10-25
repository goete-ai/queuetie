"""Focused 16.07 concurrency scenario in real copied source and wrapper."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from model_stale_publication_scenario import run_scenario
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from release_support import FIRST_LAUNCH_TIMEOUT,clean_environment,copy_sources,manifest
from first_execution import setUpModule  # first executions get the scan allowance (44.09)

class ModelStalePublicationIntegrationTests(unittest.TestCase):
    def mode(self,wrapper):
        with tempfile.TemporaryDirectory(prefix='qt stale publication mode ') as directory:
            work=Path(directory);source=work/'source';before=copy_sources(ROOT,source)
            env=clean_environment(python=sys.executable)
            if wrapper:
                p=subprocess.run([source/'queuetie','--version'],cwd=work,env=env,capture_output=True,timeout=FIRST_LAUNCH_TIMEOUT)
                self.assertEqual(p.returncode,0,p.stderr)
                marker=source/'.venv/.queuetie-bootstrap.json';stamp=(marker.read_bytes(),marker.stat().st_mtime_ns)
                command=[source/'queuetie']
            else:
                env['PYTHONPATH']=str(source/'src');command=[sys.executable,'-B','-m','queuetie']
            report=run_scenario(command,work/'scenario',env=env,startup_directory=source/'src' if wrapper else None)
            self.assertTrue(report['passed']);self.assertEqual(report['barrier_checks'],9)
            self.assertTrue(report['worker_lock_free']);self.assertTrue(report['editor_draft_preserved'])
            self.assertEqual(manifest(source),before)
            if wrapper:self.assertEqual((marker.read_bytes(),marker.stat().st_mtime_ns),stamp)
    def test_source_stale_publication(self):self.mode(False)
    def test_fresh_reused_wrapper_stale_publication(self):self.mode(True)
