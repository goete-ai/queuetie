"""22.03 integrated public CLI acceptance and incomplete-evidence regressions."""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

from five_provider_lifecycle_scenario import CHECKS, PHASES, run_scenario, scenario_passed
from five_provider_lifecycle_support import PROVIDERS, TASKS, fingerprints
from model_cli_workflow_support import offline_environment


ROOT = Path(__file__).resolve().parents[1]


class FiveProviderLifecycleIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temporary = tempfile.TemporaryDirectory(prefix='qt five-provider lifecycle ')
        cls.addClassCleanup(temporary.cleanup)
        root = Path(temporary.name)
        source = root / 'disposable source'
        # Copy only application inputs. This test owns its installation, so
        # simulated missing providers never rename authoritative source files.
        shutil.copytree(ROOT / 'src', source / 'src',
                        ignore=shutil.ignore_patterns('__pycache__', '*.pyc', '*.pyo', '*.egg-info'))
        before = fingerprints(ROOT / 'src/queuetie/provider_plugins')
        env = offline_environment()
        env['PYTHONPATH'] = str(source / 'src')
        cls.report = run_scenario([sys.executable, '-B', '-m', 'queuetie'], root / 'scenario',
            package_directory=source / 'src/queuetie', env=env, python=sys.executable,
            report_path=root / 'scenario.json')
        if fingerprints(ROOT / 'src/queuetie/provider_plugins') != before:
            raise AssertionError('lifecycle qualification modified authoritative provider source')

    def test_one_real_cli_workflow_covers_every_provider_and_lifecycle(self):
        self.assertTrue(scenario_passed(self.report))
        self.assertEqual(self.report['providers'], list(PROVIDERS))
        self.assertEqual(self.report['phases'], list(PHASES))
        self.assertCountEqual(self.report['checks'], CHECKS)
        self.assertEqual([fault['task'] for fault in self.report['faults']], list(TASKS.values()))
        self.assertTrue(self.report['provider_inputs_unchanged'])

    def test_missing_provider_phase_or_check_cannot_claim_success(self):
        for field in ('providers', 'phases', 'checks', 'commands', 'faults'):
            with self.subTest(field=field):
                report = deepcopy(self.report)
                report[field].pop()
                self.assertFalse(scenario_passed(report))
        report = deepcopy(self.report)
        deleted = report['commands'].pop()
        report['command_count'] -= 1
        report['phase_counts'][deleted['phase']] -= 1
        self.assertFalse(scenario_passed(report))

    def test_unaudited_or_different_package_commands_are_rejected(self):
        for field, value in (('active', False), ('pid', -1), ('package', '/foreign/package'),
                             ('network_blocked', False), ('token', '')):
            with self.subTest(field=field):
                report = deepcopy(self.report)
                report['commands'][0]['guard'][field] = value
                self.assertFalse(scenario_passed(report))
        report = deepcopy(self.report)
        report['commands'][1]['guard']['token'] = report['commands'][0]['guard']['token']
        self.assertFalse(scenario_passed(report))

    def test_failed_streams_mutations_and_unrestored_sources_are_rejected(self):
        report = deepcopy(self.report)
        report['commands'][0]['exit_code'] = 2
        self.assertFalse(scenario_passed(report))
        report = deepcopy(self.report)
        report['commands'][0]['stdout'] = '{}\n'
        self.assertFalse(scenario_passed(report))
        report = deepcopy(self.report)
        next(row for row in report['commands'] if row['readonly'])['readonly_preserved'] = False
        self.assertFalse(scenario_passed(report))
        report = deepcopy(self.report)
        report['provider_inputs_after'].pop('codex.py')
        self.assertFalse(scenario_passed(report))

    def test_faults_and_guard_controls_need_real_process_receipts(self):
        report = deepcopy(self.report)
        report['faults'][0]['pid'] = -1
        self.assertFalse(scenario_passed(report))
        report = deepcopy(self.report)
        report['controls'][0]['attempts'] = []
        self.assertFalse(scenario_passed(report))
        report = deepcopy(self.report)
        report['controls'][0]['attempts'][0]['token'] = 'unrelated-process'
        self.assertFalse(scenario_passed(report))

    def test_malformed_or_partial_reports_fail_closed(self):
        for report in (None, [], {}, False, {'passed': True}, {'schema_version': True}):
            self.assertFalse(scenario_passed(report))
        for field in ('commands', 'controls', 'fixtures', 'provider_inputs_before', 'faults'):
            report = deepcopy(self.report)
            report[field] = None
            self.assertFalse(scenario_passed(report))
