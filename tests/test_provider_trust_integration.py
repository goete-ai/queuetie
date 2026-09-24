"""User trust and captured workers from clean source and the real wrapper."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from provider_trust_scenario import run_scenario
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from release_support import clean_environment,copy_sources,manifest


class ProviderTrustIntegrationTests(unittest.TestCase):
    def test_source_trust_and_exact_captured_helpers(self):
        with tempfile.TemporaryDirectory(prefix='qt trust source ') as directory:
            root=Path(directory); source=root/'source'; before=copy_sources(ROOT,source)
            env=dict(clean_environment(),PYTHONPATH=str(source/'src'))
            venv=root/'env'
            result=subprocess.run([sys.executable,'-m','venv',str(venv)],cwd=root,env=env,capture_output=True,text=True,timeout=90)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            report=run_scenario(venv/'bin/python',root/'scenario',env=env)
            self.assertTrue(report['exact_capture']); self.assertTrue(report['provider_free_authoring'])
            self.assertEqual(len(report['cases']),12)
            self.assertEqual(manifest(source),before)

    def test_fresh_reused_wrapper_trust_and_exact_captured_helpers(self):
        with tempfile.TemporaryDirectory(prefix='qt trust wrapper ') as directory:
            root=Path(directory); source=root/'source'; before=copy_sources(ROOT,source)
            env=clean_environment(python=sys.executable)
            def version():
                result=subprocess.run([source/'queuetie','--version'],cwd=root,env=env,
                                      capture_output=True,text=True,timeout=90)
                self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            version(); marker=source/'.venv/.queuetie-bootstrap.json'
            original=marker.read_bytes(),marker.stat().st_mtime_ns
            report=run_scenario(source/'.venv/bin/python',root/'scenario',
                                env=dict(env,PYTHONPATH=str(source/'src')))
            self.assertTrue(report['passed']);self.assertEqual(len(report['cases']),12)
            version();self.assertEqual((marker.read_bytes(),marker.stat().st_mtime_ns),original)
            self.assertEqual(manifest(source),before)
