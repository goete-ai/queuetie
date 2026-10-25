"""13.08 shared acceptance through isolated source and fresh-wrapper launches.

DistributionTests runs exactly the same scenario from its sdist-built wheel.
"""
from __future__ import annotations

import os
from pathlib import Path
import sys
import tempfile
import unittest

from model_structural_scenario import PHASES, run_scenario

SOURCE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SOURCE/'scripts'))
from release_support import clean_environment, copy_sources, manifest
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


class ModelStructuralIntegrationTests(unittest.TestCase):
    def _scenario(self, wrapper):
        with tempfile.TemporaryDirectory(prefix='queuetie native qualification ') as directory:
            root = Path(directory)
            source = root/'source with spaces'
            before = copy_sources(SOURCE, source)
            env = clean_environment(python=sys.executable)
            if wrapper:
                command, startup = [source/'queuetie'], source/'src'
            else:
                command, startup = [sys.executable, '-m', 'queuetie'], None
                env['PYTHONPATH'] = str(source/'src')
            result = run_scenario(command, root/'project with spaces', env=env,
                                  package_directory=source/'src/queuetie', startup_directory=startup)
            self.assertTrue(result['passed'])
            self.assertEqual(result['phases'], list(PHASES))
            self.assertTrue(result['provider_guard_active'])
            self.assertTrue(result['candidates_unchanged'])
            self.assertTrue(all(row['guard']['pid'] == row['pid'] for row in result['commands']))
            self.assertEqual(manifest(source), before, 'acceptance modified installed source inputs')
            if wrapper:
                self.assertTrue((source/'.venv/.queuetie-bootstrap.json').exists())
            else:
                self.assertFalse((source/'.venv').exists())

    def test_source_cli_structural_model_workflow(self):
        self._scenario(False)

    def test_fresh_wrapper_structural_model_workflow(self):
        self._scenario(True)
