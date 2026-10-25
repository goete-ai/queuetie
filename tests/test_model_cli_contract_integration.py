"""16.06 wire contract in real source and fresh/reused wrapper commands."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from model_cli_contract_scenario import run_scenario
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from release_support import clean_environment, copy_sources, manifest
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


class ModelCLIContractIntegrationTests(unittest.TestCase):
    def run_mode(self, wrapper):
        with tempfile.TemporaryDirectory(prefix='qt model CLI contract ') as name:
            work = Path(name); source = work/'source'; before = copy_sources(ROOT,source)
            env = clean_environment(python=sys.executable)
            if wrapper:
                proc = subprocess.run([source/'queuetie','--version'],cwd=work,env=env,
                                      capture_output=True,timeout=120)
                self.assertEqual(proc.returncode,0,proc.stderr)
                marker = source/'.venv/.queuetie-bootstrap.json'
                stamp = marker.read_bytes(),marker.stat().st_mtime_ns
                command = [source/'queuetie']
            else:
                env['PYTHONPATH'] = str(source/'src')
                command = [sys.executable,'-B','-m','queuetie']
            result = run_scenario(command,work/'scenario',env=env)
            self.assertTrue(result['passed']); self.assertTrue(result['complete_policy_reports'])
            self.assertTrue(result['worker_chatter_isolated'])
            self.assertEqual(result['interrupt_checks'],5); self.assertEqual(result['pipe_checks'],7)
            self.assertEqual(manifest(source),before)
            if wrapper: self.assertEqual((marker.read_bytes(),marker.stat().st_mtime_ns),stamp)

    def test_source_model_cli_contract(self): self.run_mode(False)

    def test_fresh_reused_wrapper_model_cli_contract(self): self.run_mode(True)
