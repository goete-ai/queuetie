"""All-origin resolution in copied source and a fresh/reused wrapper environment."""
import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from provider_resolution_scenario import run_scenario
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from release_support import clean_environment,copy_sources,manifest
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


@unittest.skipUnless(importlib.util.find_spec('setuptools'),'resolver wheel verification needs setuptools')
class ProviderResolutionIntegrationTests(unittest.TestCase):
    def run_command(self,argv,root,env):
        result=subprocess.run(list(map(str,argv)),cwd=root,env=env,text=True,capture_output=True,timeout=120)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)

    def test_source_resolver_all_origins_and_real_plugin_wheel(self):
        with tempfile.TemporaryDirectory(prefix='qt resolver source ') as directory:
            root=Path(directory);source=root/'source';before=copy_sources(ROOT,source)
            env=clean_environment();venv=root/'env'
            self.run_command([sys.executable,'-m','venv',venv],root,env)
            report=run_scenario(venv/'bin/python',root/'scenario',env=dict(env,PYTHONPATH=str(source/'src')))
            self.assertTrue(report['all_origins'])
            self.assertTrue(report['ordinary_cli_provider_free'])
            self.assertTrue(report['no_fallback'])
            self.assertEqual(len(report['cases']),12)
            self.assertIn(str(source),report['origin'])
            self.assertEqual(manifest(source),before)

    def test_fresh_reused_wrapper_resolver_all_origins_and_real_plugin_wheel(self):
        with tempfile.TemporaryDirectory(prefix='qt resolver wrapper ') as directory:
            root=Path(directory);source=root/'source';before=copy_sources(ROOT,source)
            env=clean_environment(python=sys.executable)
            self.run_command([source/'queuetie','--version'],root,env)
            marker=source/'.venv/.queuetie-bootstrap.json';stamp=marker.read_bytes(),marker.stat().st_mtime_ns
            report=run_scenario(source/'.venv/bin/python',root/'scenario',env=dict(env,PYTHONPATH=str(source/'src')))
            self.assertTrue(report['all_origins'])
            self.assertTrue(report['ordinary_cli_provider_free'])
            self.assertTrue(report['no_fallback'])
            self.assertEqual(len(report['cases']),12)
            self.run_command([source/'queuetie','--version'],root,env)
            self.assertEqual((marker.read_bytes(),marker.stat().st_mtime_ns),stamp)
            self.assertEqual(manifest(source),before)
