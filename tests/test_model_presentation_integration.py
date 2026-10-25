"""16.05 source and fresh/reused wrapper acceptance; wheel uses same scenario."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from model_presentation_scenario import run_scenario
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from release_support import copy_sources,clean_environment,manifest
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


class ModelPresentationIntegrationTests(unittest.TestCase):
    def test_source_presentation_and_completion(self):
        with tempfile.TemporaryDirectory(prefix='qt presentation source ') as name:
            work=Path(name);source=work/'source';before=copy_sources(ROOT,source)
            result=run_scenario([sys.executable,'-B','-m','queuetie'],work/'scenario',
                env=dict(clean_environment(python=sys.executable),PYTHONPATH=str(source/'src')),
                completion_asset=source/'src/queuetie/shell/queuetie.bash',python=sys.executable)
            self.assertTrue(result['passed']);self.assertTrue(result['plugins_not_executed_by_completion'])
            self.assertEqual(manifest(source),before)

    def test_fresh_reused_wrapper_presentation_and_completion(self):
        with tempfile.TemporaryDirectory(prefix='qt presentation wrapper ') as name:
            work=Path(name);source=work/'source';before=copy_sources(ROOT,source)
            env=clean_environment(python=sys.executable)
            proc=subprocess.run([source/'queuetie','--version'],cwd=work,env=env,capture_output=True,text=True,timeout=120)
            self.assertEqual(proc.returncode,0,proc.stderr)
            marker=source/'.venv/.queuetie-bootstrap.json';stamp=marker.read_bytes(),marker.stat().st_mtime_ns
            result=run_scenario([source/'queuetie'],work/'scenario',env=env,
                completion_asset=source/'src/queuetie/shell/queuetie.bash',python=source/'.venv/bin/python')
            self.assertTrue(result['passed']);self.assertTrue(result['credential_and_chatter_guards'])
            self.assertEqual((marker.read_bytes(),marker.stat().st_mtime_ns),stamp)
            self.assertEqual(manifest(source),before)
