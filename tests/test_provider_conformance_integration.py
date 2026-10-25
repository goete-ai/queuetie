"""The shipped examples, built and actually installed in source/wrapper environments."""
import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from provider_conformance_scenario import run_scenario
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from release_support import clean_environment,copy_sources,manifest
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


@unittest.skipUnless(importlib.util.find_spec('setuptools'),'example wheel verification needs setuptools')
class ProviderConformanceIntegrationTests(unittest.TestCase):
    def run_command(self,argv,root,env):
        r=subprocess.run(list(map(str,argv)),cwd=root,env=env,text=True,capture_output=True,timeout=120)
        self.assertEqual(r.returncode,0,r.stdout+r.stderr)

    def test_shipped_examples_in_copied_source_environment(self):
        with tempfile.TemporaryDirectory(prefix='qt conformance source ') as directory:
            root=Path(directory);source=root/'source';before=copy_sources(ROOT,source)
            env=clean_environment();venv=root/'env'
            self.run_command([sys.executable,'-m','venv',venv],root,env)
            report=run_scenario(venv/'bin/python',root/'scenario',env=dict(env,PYTHONPATH=str(source/'src')),
                                examples_root=source/'docs/examples/providers')
            self.assertTrue(report['passed']);self.assertEqual(len(report['cases']),8)
            self.assertIn(str(source),report['origin']);self.assertEqual(manifest(source),before)

    def test_shipped_examples_in_fresh_and_reused_wrapper(self):
        with tempfile.TemporaryDirectory(prefix='qt conformance wrapper ') as directory:
            root=Path(directory);source=root/'source';before=copy_sources(ROOT,source)
            env=clean_environment(python=sys.executable)
            self.run_command([source/'queuetie','--version'],root,env)
            marker=source/'.venv/.queuetie-bootstrap.json';stamp=marker.read_bytes(),marker.stat().st_mtime_ns
            report=run_scenario(source/'.venv/bin/python',root/'scenario',env=dict(env,PYTHONPATH=str(source/'src')),
                                examples_root=source/'docs/examples/providers')
            self.assertTrue(report['passed']);self.assertIn(str(source),report['origin'])
            self.run_command([source/'queuetie','--version'],root,env)
            self.assertEqual(stamp,(marker.read_bytes(),marker.stat().st_mtime_ns))
            self.assertEqual(manifest(source),before)
