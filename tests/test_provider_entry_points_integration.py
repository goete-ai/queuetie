"""Real wheels, distinct interpreters, source and fresh/reused wrapper acceptance."""
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from provider_entry_points_scenario import run_scenario
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from release_support import clean_environment,copy_sources,manifest
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


@unittest.skipUnless(importlib.util.find_spec('setuptools'),'entry-point wheel verification needs setuptools')
class EntryPointIntegrationTests(unittest.TestCase):
    def run_command(self,argv,root,env):
        result=subprocess.run([str(a) for a in argv],cwd=root,env=env,text=True,capture_output=True,timeout=120)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)

    def test_source_active_interpreter_real_plugin_distributions(self):
        with tempfile.TemporaryDirectory(prefix='qt entry source ') as directory:
            root=Path(directory);source=root/'source';before=copy_sources(ROOT,source)
            env=clean_environment()
            venv=root/'env';self.run_command([sys.executable,'-m','venv',venv],root,env)
            report=run_scenario(venv/'bin/python',root/'scenario',env=dict(env,PYTHONPATH=str(source/'src')))
            self.assertTrue(report['installed_import_positive_control'])
            self.assertTrue(report['wrong_interpreter_reported'])
            self.assertEqual(len(report['rows']),4)
            self.assertEqual(manifest(source),before)

    def test_fresh_wrapper_active_interpreter_and_reuse(self):
        with tempfile.TemporaryDirectory(prefix='qt entry wrapper ') as directory:
            root=Path(directory);source=root/'source';before=copy_sources(ROOT,source)
            env=clean_environment(python=sys.executable)
            self.run_command([source/'queuetie','--version'],root,env)
            marker=source/'.venv/.queuetie-bootstrap.json';saved=(marker.read_bytes(),marker.stat().st_mtime_ns)
            report=run_scenario(source/'.venv/bin/python',root/'scenario',env=dict(env,PYTHONPATH=str(source/'src')))
            self.assertTrue(report['ordinary_cli_provider_free'])
            self.assertTrue(report['wrong_interpreter_reported'])
            self.run_command([source/'queuetie','--version'],root,env)
            self.assertEqual((marker.read_bytes(),marker.stat().st_mtime_ns),saved)
            self.assertEqual(manifest(source),before)
