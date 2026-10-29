"""Keep the shared workflow's regression owners executable and distributable."""
from __future__ import annotations

import ast
import json
from pathlib import Path
import unittest

from model_structural_scenario import PHASES

ROOT = Path(__file__).resolve().parents[1]
COVERAGE = json.loads((ROOT/'tests/fixtures/model_overrides/structural-coverage.json').read_text(encoding='utf-8'))
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


class ModelStructuralOwnershipTests(unittest.TestCase):
    def test_every_native_field_task_has_existing_executable_regression_owners(self):
        self.assertEqual(COVERAGE['schema'], 1)
        self.assertEqual([o['task'] for o in COVERAGE['owners']], [f'13.{n:02d}' for n in range(1,9)])
        for owner in COVERAGE['owners']:
            self.assertTrue(owner['responsibility'])
            self.assertTrue(owner['tests'])
            for relative in owner['tests']:
                with self.subTest(owner=owner['task'], path=relative):
                    tree = ast.parse((ROOT/relative).read_bytes(), relative)
                    self.assertTrue(any(isinstance(n,ast.FunctionDef) and n.name.startswith('test_')
                                        for n in ast.walk(tree)), relative)

    def test_historical_regression_owners_and_shared_launch_paths_remain_present(self):
        self.assertEqual(COVERAGE['launches'], ['source','wrapper','wheel'])
        for relative in [COVERAGE['scenario'],COVERAGE['runner'],*COVERAGE['inherited_regressions']]:
            self.assertTrue((ROOT/relative).is_file(), relative)
        scenario = (ROOT/COVERAGE['scenario']).read_text(encoding='utf-8')
        self.assertIn('ScenarioCommands', scenario)
        for phase in PHASES:
            self.assertIn(phase, scenario)
        installed = (ROOT/'tests/test_distribution.py').read_text(encoding='utf-8')
        self.assertIn('from model_structural_scenario import', installed)
        self.assertIn('structural_scenario([command]', installed)

    def test_qualification_documents_exact_scope_and_does_not_close_other_gates(self):
        text = (ROOT/'docs/MODEL-QUALIFICATION.md').read_text(encoding='utf-8')
        self.assertIn('scripts/verify_model_metadata.py', text)
        self.assertIn('scripts/test.py', text)
        for item in ('13.08','G13.1','07.01','Python 3.11','source','wrapper','wheel'):
            self.assertIn(item, text)
        self.assertIn('provider validation', COVERAGE['not_qualified'])
        self.assertIn('full release', COVERAGE['not_qualified'])
