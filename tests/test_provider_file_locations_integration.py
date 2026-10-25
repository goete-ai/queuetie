"""Actual interpreter/install-mode checks for captured external discovery."""
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from provider_file_locations_scenario import run_scenario
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
from release_support import clean_environment, copy_sources, manifest
from path_fixtures import located
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


class FileProviderIntegrationTests(unittest.TestCase):
    def command(self, argv, *, cwd, env):
        result = subprocess.run([str(a) for a in argv], cwd=cwd, env=env,
                                text=True, capture_output=True, timeout=120)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result

    def test_relocated_source_configured_file_provider_workflow(self):
        with tempfile.TemporaryDirectory(prefix='queuetie external source ') as directory:
            root = Path(directory); source = root/'source Ω'
            before = copy_sources(ROOT, source)
            report = run_scenario(sys.executable, root/'outside', package_directory=source/'src/queuetie',
                                  env=dict(clean_environment(), PYTHONPATH=str(source/'src')))
            self.assertTrue(report['positive_control'])
            self.assertTrue(report['ordinary_cli_provider_free'])
            self.assertEqual(manifest(source), before)

    def test_fresh_and_reused_wrapper_configured_file_provider_workflow(self):
        with tempfile.TemporaryDirectory(prefix='queuetie external wrapper ') as directory:
            root = Path(directory); source = root/'source Ω'
            before = copy_sources(ROOT, source)
            env = clean_environment(python=sys.executable)
            self.command([source/'queuetie', '--version'], cwd=root, env=env)
            marker = source/'.venv/.queuetie-bootstrap.json'
            saved = marker.read_bytes(), marker.stat().st_mtime_ns
            report = run_scenario(source/'.venv/bin/python', root/'outside',
                                  package_directory=source/'src/queuetie',
                                  env=dict(env, PYTHONPATH=str(source/'src')))
            self.assertTrue(report['provider_sentinel_absent'])
            self.command([source/'queuetie', '--version'], cwd=root, env=env)
            self.assertEqual((marker.read_bytes(), marker.stat().st_mtime_ns), saved)
            self.assertEqual(manifest(source), before)

    @unittest.skipUnless(importlib.util.find_spec('setuptools'), 'editable verification needs setuptools')
    def test_offline_editable_configured_file_provider_workflow(self):
        with tempfile.TemporaryDirectory(prefix='queuetie external editable ') as directory:
            root = Path(directory); source = root/'source Ω'
            copy_sources(ROOT, source)
            output = root/'wheels'; output.mkdir()
            env = clean_environment()
            self.command([sys.executable, '-c',
                          'from setuptools.build_meta import build_editable; import sys; build_editable(sys.argv[1])',
                          output], cwd=source, env=env)
            wheel, = output.glob('*.whl')
            venv = root/'venv'
            self.command([sys.executable, '-m', 'venv', venv], cwd=root, env=env)
            python = venv/'bin/python'
            self.command([python, '-m', 'pip', 'install', '--no-index', '--no-deps', wheel], cwd=root, env=env)
            before = manifest(source)
            report = run_scenario(python, root/'outside', package_directory=source/'src/queuetie', env=env)
            self.assertEqual(report['interpreter'], located(python))
            self.assertEqual(manifest(source), before)
