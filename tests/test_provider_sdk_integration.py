"""Public SDK acceptance; DistributionTests repeats the installed-wheel row."""
from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from provider_sdk_scenario import run_scenario

SOURCE = Path(__file__).resolve().parents[1]
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


class ProviderSDKIntegrationTests(unittest.TestCase):
    def test_external_plugin_uses_source_sdk_and_explicit_entrypoint_object(self):
        with tempfile.TemporaryDirectory(prefix='queuetie provider SDK source ') as directory:
            result = run_scenario(sys.executable, Path(directory)/'outside project',
                                  env=dict(os.environ, PYTHONPATH=str(SOURCE/'src')))
            self.assertTrue(result['passed'])
            self.assertEqual(Path(result['api_origin']).resolve(), SOURCE/'src/queuetie/provider_api.py')

    def test_fresh_wrapper_interpreter_exposes_sdk_without_dependencies(self):
        sys.path.insert(0, str(SOURCE/'scripts'))
        from release_support import FIRST_LAUNCH_TIMEOUT, copy_sources, clean_environment
        with tempfile.TemporaryDirectory(prefix='queuetie provider SDK wrapper ') as directory:
            root = Path(directory); source = root/'source with spaces'
            copy_sources(SOURCE, source)
            env = clean_environment(python=sys.executable)
            command = [str(source/'queuetie'), '--version']
            # The first run executes three new executables; see FIRST_LAUNCH_TIMEOUT.
            first = subprocess.run(command, cwd=root, env=env, text=True, capture_output=True,
                                   timeout=FIRST_LAUNCH_TIMEOUT)
            self.assertEqual(first.returncode, 0, first.stderr)
            marker = source/'.venv/.queuetie-bootstrap.json'
            self.assertTrue(marker.is_file())
            stamp = marker.read_bytes(), marker.stat().st_mtime_ns
            second = subprocess.run(command, cwd=root, env=env, text=True, capture_output=True, timeout=30)
            self.assertEqual(second.returncode, 0, second.stderr)
            self.assertEqual((marker.read_bytes(), marker.stat().st_mtime_ns), stamp)
            # The wrapper executes only the CLI. Exercise the SDK using its actual
            # new interpreter and the same explicit checkout path, not a new CLI.
            result = run_scenario(source/'.venv/bin/python', root/'outside project',
                                  env=dict(env, PYTHONPATH=str(source/'src')))
            self.assertTrue(result['passed'])
            self.assertEqual(Path(result['api_origin']).resolve(), (source/'src/queuetie/provider_api.py').resolve())
