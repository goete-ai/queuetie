"""Public provider commands through copied source and actual fresh/reused wrapper."""
import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from provider_admin_scenario import run_scenario
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from release_support import clean_environment,copy_sources,manifest
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


@unittest.skipUnless(importlib.util.find_spec('setuptools'),'provider wheel build needs setuptools')
class ProviderAdminIntegrationTests(unittest.TestCase):
    def run_command(self,argv,root,env):
        p=subprocess.run(list(map(str,argv)),cwd=root,env=env,text=True,capture_output=True,timeout=120)
        self.assertEqual(p.returncode,0,p.stdout+p.stderr)

    def test_public_administration_in_copied_source_with_installed_plugin(self):
        with tempfile.TemporaryDirectory(prefix='qt admin source ') as name:
            root=Path(name);source=root/'source';before=copy_sources(ROOT,source)
            env=clean_environment();venv=root/'env'
            self.run_command([sys.executable,'-m','venv',venv],root,env)
            report=run_scenario(venv/'bin/python',root/'scenario',env=dict(env,PYTHONPATH=str(source/'src')),
                                examples_root=source/'docs/examples/providers')
            self.assertTrue(report['passed']);self.assertTrue(report['all_origins'])
            self.assertEqual(len(report['cases']),10);self.assertTrue(report['fixtures_restored'])
            self.assertIn(str(source),report['origin']);self.assertEqual(manifest(source),before)
            self.assertEqual(len(report['records']),19)

    def test_public_administration_through_actual_fresh_and_reused_wrapper(self):
        with tempfile.TemporaryDirectory(prefix='qt admin wrapper ') as name:
            root=Path(name);source=root/'source';before=copy_sources(ROOT,source)
            env=clean_environment(python=sys.executable)
            self.run_command([source/'queuetie','--version'],root,env)
            marker=source/'.venv/.queuetie-bootstrap.json';stamp=marker.read_bytes(),marker.stat().st_mtime_ns
            report=run_scenario(source/'.venv/bin/python',root/'scenario',env=dict(env,PYTHONPATH=str(source/'src')),
                               examples_root=source/'docs/examples/providers',command=[source/'queuetie'])
            self.assertTrue(report['passed']);self.assertTrue(report['all_origins'])
            self.assertIn(str(source),report['origin']);self.assertEqual(len(report['cases']),10)
            self.assertTrue(all(r['argv'][0]==str(source/'queuetie') for r in report['records']))
            self.run_command([source/'queuetie','--version'],root,env)
            self.assertEqual(stamp,(marker.read_bytes(),marker.stat().st_mtime_ns))
            self.assertEqual(manifest(source),before)
