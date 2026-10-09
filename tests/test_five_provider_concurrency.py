"""Task 22.03 real CLI barriers over every shipped provider."""
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest

from five_provider_concurrency_scenario import (
    CHECKS, FIRST_PARTY, PHASES, run_scenario, scenario_passed,
)
from model_cli_workflow_support import offline_environment


ROOT = Path(__file__).resolve().parents[1]


class FiveProviderConcurrencyTests(unittest.TestCase):
    def test_missing_fixture_does_not_leave_startup_instrumentation(self):
        with tempfile.TemporaryDirectory(prefix='qt five provider setup ') as directory:
            work = Path(directory)
            startup = work / 'startup'
            startup.mkdir()
            with self.assertRaises(FileNotFoundError):
                run_scenario([sys.executable, '-B', '-m', 'queuetie'], work / 'scenario',
                    env=offline_environment(), startup_directory=startup,
                    package_directory=ROOT / 'src/queuetie', fixture_root=work / 'missing')
            self.assertFalse((startup / 'sitecustomize.py').exists())

    def test_preexisting_dangling_startup_hook_is_not_written_or_removed(self):
        with tempfile.TemporaryDirectory(prefix='qt five provider hook ownership ') as directory:
            work = Path(directory)
            startup = work / 'startup'
            startup.mkdir()
            hook = startup / 'sitecustomize.py'
            target = work / 'not-created.py'
            hook.symlink_to(target)
            with self.assertRaises(AssertionError):
                run_scenario([sys.executable, '-B', '-m', 'queuetie'], work / 'scenario',
                    env=offline_environment(), startup_directory=startup,
                    package_directory=ROOT / 'src/queuetie', fixture_root=ROOT)
            self.assertTrue(hook.is_symlink())
            self.assertEqual(hook.readlink(), target)
            self.assertFalse(target.exists())

    def test_all_providers_reject_stale_publication_and_keep_coherent_snapshots(self):
        with tempfile.TemporaryDirectory(prefix='qt five provider concurrency ') as directory:
            work = Path(directory)
            environment = offline_environment()
            environment['PYTHONPATH'] = str(ROOT / 'src')
            report = run_scenario([sys.executable, '-B', '-m', 'queuetie'], work / 'scenario',
                env=environment, report_path=work / 'report.json',
                package_directory=ROOT / 'src/queuetie', fixture_root=ROOT)
            self.assertTrue(scenario_passed(report))
            self.assertEqual(len(report['checks']), len(CHECKS) * len(FIRST_PARTY))
            self.assertEqual(report['completed_phases'], list(PHASES))
            for change in ('provider', 'check', 'duplicate', 'phase', 'command',
                           'preservation', 'boolean-exit', 'stdout', 'missing-evidence',
                           'false-retry', 'worker-pid', 'reader-pid', 'reader-contention'):
                damaged = deepcopy(report)
                if change == 'provider':
                    damaged['providers'].pop()
                elif change == 'check':
                    damaged['checks'].pop()
                elif change == 'duplicate':
                    damaged['checks'].append(deepcopy(damaged['checks'][0]))
                elif change == 'phase':
                    damaged['completed_phases'].pop()
                elif change == 'command':
                    damaged['records'][0]['exit_code'] = 99
                elif change == 'preservation':
                    damaged['journal_unchanged'] = False
                elif change == 'boolean-exit':
                    damaged['records'][0]['exit_code'] = False
                elif change == 'stdout':
                    damaged['records'][0]['stdout'] = '{"ok":true}\n'
                elif change == 'missing-evidence':
                    entry = next(row for row in damaged['checks'] if row['check'] == 'task-conflict')
                    del entry['evidence']['no_partial_publication']
                elif change == 'false-retry':
                    entry = next(row for row in damaged['checks'] if row['check'] == 'config-conflict')
                    entry['evidence']['fresh_retry'] = False
                elif change == 'worker-pid':
                    entry = next(row for row in damaged['checks'] if row['check'] == 'worker-lock-free')
                    entry['evidence']['worker_receipt']['pid'] += 1
                elif change == 'reader-pid':
                    entry = next(row for row in damaged['checks'] if row['check'] == 'coherent-reader')
                    entry['evidence']['reader_receipt']['pid'] += 1
                elif change == 'reader-contention':
                    entry = next(row for row in damaged['checks'] if row['check'] == 'coherent-reader')
                    entry['evidence']['reader_receipt']['contended'] = False
                with self.subTest(damaged=change):
                    self.assertFalse(scenario_passed(damaged))


if __name__ == '__main__':
    unittest.main()
