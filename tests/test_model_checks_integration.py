"""Public explicit-check workflow in copied sources and a real fresh wrapper."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from model_checks_scenario import run_scenario
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from release_support import copy_sources,clean_environment,manifest
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


class ModelChecksIntegrationTests(unittest.TestCase):
    def test_copied_source_checks(self):
        with tempfile.TemporaryDirectory(prefix='qt model checks source ') as name:
            root=Path(name);source=root/'source';before=copy_sources(ROOT,source)
            env=dict(clean_environment(python=sys.executable),PYTHONPATH=str(source/'src'))
            report=run_scenario([sys.executable,'-B','-m','queuetie'],root/'scenario',env=env)
            self.assertTrue(report['passed']);self.assertEqual(report['commands'],36)
            self.assertTrue(report['all_checks_readonly']);self.assertEqual(manifest(source),before)

    def test_fresh_and_reused_wrapper_checks(self):
        with tempfile.TemporaryDirectory(prefix='qt model checks wrapper ') as name:
            root=Path(name);source=root/'source';before=copy_sources(ROOT,source)
            env=clean_environment(python=sys.executable)
            proc=subprocess.run([source/'queuetie','--version'],cwd=root,env=env,
                                capture_output=True,text=True,timeout=120)
            self.assertEqual(proc.returncode,0,proc.stdout+proc.stderr)
            marker=source/'.venv/.queuetie-bootstrap.json';stamp=marker.read_bytes(),marker.stat().st_mtime_ns
            report=run_scenario([source/'queuetie'],root/'scenario',env=env)
            self.assertTrue(report['passed']);self.assertEqual(report['commands'],36)
            self.assertTrue(report['scheduling_unchanged']);self.assertTrue(report['complete_scope_reports'])
            self.assertEqual((marker.read_bytes(),marker.stat().st_mtime_ns),stamp)
            self.assertEqual(manifest(source),before)
