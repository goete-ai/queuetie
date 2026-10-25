"""15.01 discovery under actual source, wrapper and editable interpreters."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from provider_discovery_scenario import run_scenario
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
from release_support import copy_sources, clean_environment, manifest
from path_fixtures import located
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


class ProviderDiscoveryIntegrationTests(unittest.TestCase):
    def command(self, argv, *, cwd, env, timeout=120):
        result = subprocess.run([str(a) for a in argv], cwd=cwd, env=env,
                                text=True, capture_output=True, timeout=timeout)
        self.assertEqual(result.returncode, 0, result.stdout+result.stderr)
        return result

    def test_relocated_source_with_unicode_spaces_and_no_project(self):
        with tempfile.TemporaryDirectory(prefix='queuetie discovery source ') as directory:
            root = Path(directory); source = root/'relocated source Ω'
            before = copy_sources(ROOT, source)
            report = run_scenario(sys.executable, root/'unrelated cwd',
                                  package_directory=source/'src/queuetie',
                                  env=dict(clean_environment(), PYTHONPATH=str(source/'src')))
            self.assertTrue(report['ordinary_cli_provider_free'])
            self.assertEqual([r['case'] for r in report['rows']],
                             ['no_project_config', 'all_disabled', 'additional_and_lookalike_roots',
                              'explicit_root_and_changed_cwd', 'missing_bundled_root', 'empty_bundled_root'])
            self.assertEqual(manifest(source), before)

    def test_symlinked_source_invocation_uses_actual_runtime_package(self):
        with tempfile.TemporaryDirectory(prefix='queuetie discovery link ') as directory:
            root = Path(directory); source = root/'real source'; copy_sources(ROOT, source)
            alias = root/'source alias Ω'; alias.symlink_to(source, target_is_directory=True)
            report = run_scenario(sys.executable, root/'outside',
                                  package_directory=source/'src/queuetie',
                                  env=dict(clean_environment(), PYTHONPATH=str(alias/'src')))
            self.assertEqual(report['package_directory'], str((source/'src/queuetie').resolve()))
            self.assertEqual(report['rows'][0]['report']['roots'][0]['path'],
                             str((source/'src/queuetie/provider_plugins').resolve()))

    def test_fresh_wrapper_and_reused_environment_keep_bundled_discovery(self):
        with tempfile.TemporaryDirectory(prefix='queuetie discovery wrapper ') as directory:
            root = Path(directory); source = root/'source Ω'; before = copy_sources(ROOT, source)
            env = clean_environment(python=sys.executable)
            launcher = root/'queuetie link'; launcher.symlink_to(source/'queuetie')
            command = [launcher, '--version']
            self.command(command, cwd=root, env=env)
            marker = source/'.venv/.queuetie-bootstrap.json'
            saved = marker.read_bytes(), marker.stat().st_mtime_ns
            report = run_scenario(source/'.venv/bin/python', root/'outside',
                                  package_directory=source/'src/queuetie',
                                  env=dict(env, PYTHONPATH=str(source/'src')))
            self.assertTrue(report['fixtures_restored'])
            self.command(command, cwd=root, env=env)
            self.assertEqual((marker.read_bytes(), marker.stat().st_mtime_ns), saved)
            self.assertEqual(manifest(source), before)

    @unittest.skipUnless(importlib.util.find_spec('setuptools'), 'editable verification needs setuptools')
    def test_actual_offline_editable_install_resolves_its_own_source_package(self):
        with tempfile.TemporaryDirectory(prefix='queuetie discovery editable ') as directory:
            root = Path(directory); source = root/'editable source Ω'; copy_sources(ROOT, source)
            output = root/'wheels'; output.mkdir()
            env = clean_environment()
            self.command([sys.executable, '-c',
                          'from setuptools.build_meta import build_editable; import sys; build_editable(sys.argv[1])',
                          output], cwd=source, env=env)
            wheel, = output.glob('*.whl')
            venv = root/'editable env'
            self.command([sys.executable, '-m', 'venv', venv], cwd=root, env=env)
            python = venv/'bin/python'
            self.command([python, '-m', 'pip', 'install', '--no-index', '--no-deps', wheel], cwd=root, env=env)
            self.command([venv/'bin/queuetie', '--version'], cwd=root, env=env)
            before = manifest(source)
            report = run_scenario(python, root/'outside', package_directory=source/'src/queuetie', env=env)
            self.assertEqual(report['package_directory'], str((source/'src/queuetie').resolve()))
            self.assertEqual(report['interpreter'], located(python))
            self.assertEqual(manifest(source), before)
