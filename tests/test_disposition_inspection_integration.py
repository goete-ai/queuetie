"""24.05 native API and CLI inspection in source and wrapper environments."""
from __future__ import annotations
import os
from pathlib import Path
import subprocess
import sys

from disposition_inspection_scenario import run_scenario
from test_product import ProductCase, ROOT
from path_fixtures import located, within
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


class DispositionInspectionIntegrationTests(ProductCase):
    def test_source_interpreter_inspection_workflow(self):
        report = run_scenario(sys.executable, self.root / 'source acceptance',
                              env=dict(os.environ, PYTHONPATH=str(ROOT / 'src')))
        self.assertTrue(report['passed'])
        self.assertIn(str(ROOT / 'src'), report['api_origin'])
        self.assertTrue(report['retained_historical_values'])
        self.assertTrue(report['no_provider_launch'])

    def test_fresh_and_reused_wrapper_inspection_workflow(self):
        sys.path.insert(0, str(ROOT / 'scripts'))
        from release_support import clean_environment, copy_sources
        source = self.root / 'source with spaces'
        copy_sources(ROOT, source)
        env = clean_environment(python=sys.executable)
        wrapper = source / 'queuetie'
        bootstrapped = subprocess.run([str(wrapper), '--version'], cwd=self.root, env=env,
                                     text=True, capture_output=True, timeout=90)
        self.assertEqual(bootstrapped.returncode, 0, bootstrapped.stdout + bootstrapped.stderr)
        marker = source / '.venv/.queuetie-bootstrap.json'
        stamp = marker.read_bytes(), marker.stat().st_mtime_ns
        python = source / '.venv/bin/python'
        for name in ('fresh acceptance', 'reused acceptance'):
            # Match the wrapper's explicit source selection; this interpreter
            # deliberately does not install the checkout into site-packages.
            report = run_scenario(python, self.root / name,
                                  env=dict(env, PYTHONPATH=str(source / 'src')))
            self.assertTrue(report['passed'])
            self.assertEqual(report['interpreter'], located(python))
            self.assertTrue(within(report['api_origin'], source / 'src'), report['api_origin'])
            reused = subprocess.run([str(wrapper), '--version'], cwd=self.root, env=env,
                                    text=True, capture_output=True, timeout=90)
            self.assertEqual(reused.returncode, 0, reused.stdout + reused.stderr)
            self.assertEqual(reused.stderr, '')
            self.assertEqual((marker.read_bytes(), marker.stat().st_mtime_ns), stamp)
