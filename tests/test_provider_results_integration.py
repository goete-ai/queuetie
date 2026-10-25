"""Data-boundary acceptance from real source and fresh wrapper interpreters."""
from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from provider_results_scenario import run_scenario

ROOT = Path(__file__).resolve().parents[1]
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


class ProviderResultsIntegrationTests(unittest.TestCase):
    def test_source_boundary_from_outside_project(self):
        with tempfile.TemporaryDirectory(prefix='queuetie results source ') as directory:
            report = run_scenario(sys.executable, Path(directory)/'outside',
                                  env=dict(os.environ, PYTHONPATH=str(ROOT/'src')))
            self.assertEqual(len(report['statuses']), 6)
            for name, origin in report['origins'].items():
                self.assertEqual(Path(origin).resolve(), ROOT/'src/queuetie'/(name.split('.')[-1]+'.py'))

    def test_fresh_wrapper_interpreter_uses_same_boundary_and_reuses_bootstrap(self):
        sys.path.insert(0, str(ROOT/'scripts'))
        from release_support import FIRST_LAUNCH_TIMEOUT, copy_sources, clean_environment
        with tempfile.TemporaryDirectory(prefix='queuetie results wrapper ') as directory:
            base = Path(directory); source = base/'source with spaces'
            copy_sources(ROOT, source)
            env = clean_environment(python=sys.executable)
            command = [str(source/'queuetie'), '--version']
            # The first run executes three new executables; see FIRST_LAUNCH_TIMEOUT.
            first = subprocess.run(command, cwd=base, env=env, text=True, capture_output=True,
                                   timeout=FIRST_LAUNCH_TIMEOUT)
            self.assertEqual(first.returncode, 0, first.stderr)
            marker = source/'.venv/.queuetie-bootstrap.json'
            saved = marker.read_bytes(), marker.stat().st_mtime_ns
            report = run_scenario(source/'.venv/bin/python', base/'outside',
                                  env=dict(env, PYTHONPATH=str(source/'src')))
            self.assertTrue(report['no_provider_execution'])
            for origin in report['origins'].values():
                self.assertTrue(Path(origin).resolve().is_relative_to((source/'src').resolve()))
            second = subprocess.run(command, cwd=base, env=env, text=True, capture_output=True, timeout=30)
            self.assertEqual(second.returncode, 0, second.stderr)
            self.assertEqual((marker.read_bytes(), marker.stat().st_mtime_ns), saved)
