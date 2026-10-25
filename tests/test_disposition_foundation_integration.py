"""24.06 integrated foundation qualification in source and wrapper environments."""
from __future__ import annotations

import os
import subprocess
import sys

from disposition_foundation_scenario import run_scenario
from test_product import ProductCase, ROOT
from path_fixtures import located, within
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


class DispositionFoundationIntegrationTests(ProductCase):
    def test_source_interpreter_foundation_workflow(self):
        report = run_scenario(sys.executable, self.root / 'source foundation acceptance',
                              env=dict(os.environ, PYTHONPATH=str(ROOT / 'src')))
        self.assertTrue(report['passed'])
        self.assertEqual(report['interpreter'], sys.executable)
        self.assertEqual(report['fixture_id'], 'planning-foundations-mixed-v1')
        for origin in report['api_origins'].values():
            self.assertIn(str(ROOT / 'src'), origin)
        self.assertTrue(report['truthful_completion_history'])
        self.assertTrue(report['no_providers'])

    def test_fresh_and_reused_wrapper_foundation_workflow(self):
        sys.path.insert(0, str(ROOT / 'scripts'))
        from release_support import FIRST_LAUNCH_TIMEOUT, clean_environment, copy_sources
        source = self.root / 'source with spaces'
        copy_sources(ROOT, source)
        env = clean_environment(python=sys.executable)
        wrapper = source / 'queuetie'
        # The copied wrapper's first run waits for macOS to scan its new executables (44.07).
        first = subprocess.run([str(wrapper), '--version'], cwd=self.root, env=env,
                               text=True, capture_output=True, timeout=FIRST_LAUNCH_TIMEOUT)
        self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
        marker = source / '.venv/.queuetie-bootstrap.json'
        stamp = marker.read_bytes(), marker.stat().st_mtime_ns
        python = source / '.venv/bin/python'
        for name in ('fresh foundation acceptance', 'reused foundation acceptance'):
            report = run_scenario(python, self.root / name,
                                  env=dict(env, PYTHONPATH=str(source / 'src')))
            self.assertTrue(report['passed'])
            self.assertEqual(report['interpreter'], located(python))
            for origin in report['api_origins'].values():
                self.assertTrue(within(origin, source / 'src'), origin)
                self.assertNotIn(str(ROOT / 'src'), origin)
            reused = subprocess.run([str(wrapper), '--version'], cwd=self.root, env=env,
                                    text=True, capture_output=True, timeout=90)
            self.assertEqual(reused.returncode, 0, reused.stdout + reused.stderr)
            self.assertEqual(reused.stderr, '')
            self.assertEqual((marker.read_bytes(), marker.stat().st_mtime_ns), stamp)
