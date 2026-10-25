"""One registry workflow in copied source and a fresh/reused wrapper interpreter."""
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from provider_registry_scenario import run_scenario
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from release_support import clean_environment,copy_sources,manifest
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


@unittest.skipUnless(importlib.util.find_spec('setuptools'),'registry wheel verification needs setuptools')
class ProviderRegistryIntegrationTests(unittest.TestCase):
    def command(self,argv,root,env):
        result=subprocess.run(list(map(str,argv)),cwd=root,env=env,text=True,capture_output=True,timeout=120)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)

    def test_source_registry_and_real_installed_provider(self):
        with tempfile.TemporaryDirectory(prefix='qt registry source ') as directory:
            root=Path(directory); source=root/'source'; before=copy_sources(ROOT,source)
            env=clean_environment(); venv=root/'env'
            self.command([sys.executable,'-m','venv',venv],root,env)
            report=run_scenario(venv/'bin/python',root/'scenario',env=dict(env,PYTHONPATH=str(source/'src')))
            self.assertTrue(report['provider_free_selection'])
            self.assertTrue(report['worker_identity_rejected'])
            self.assertEqual(len(report['cases']),10)
            self.assertEqual(manifest(source),before)

    def test_fresh_reused_wrapper_registry_and_real_installed_provider(self):
        with tempfile.TemporaryDirectory(prefix='qt registry wrapper ') as directory:
            root=Path(directory); source=root/'source'; before=copy_sources(ROOT,source)
            env=clean_environment(python=sys.executable)
            self.command([source/'queuetie','--version'],root,env)
            marker=source/'.venv/.queuetie-bootstrap.json'
            stamp=marker.read_bytes(),marker.stat().st_mtime_ns
            report=run_scenario(source/'.venv/bin/python',root/'scenario',env=dict(env,PYTHONPATH=str(source/'src')))
            self.assertTrue(report['provider_free_selection'])
            self.assertTrue(report['guard_positive_control'])
            self.command([source/'queuetie','--version'],root,env)
            self.assertEqual((marker.read_bytes(),marker.stat().st_mtime_ns),stamp)
            self.assertEqual(manifest(source),before)
