"""35.03: maintained test scopes, complete accounting, timings and progress.

Fixture trees copy only scripts/test.py, so these checks never run the real
suite. Timing assertions use lower bounds guaranteed by sleep(), not speed limits.
"""
from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import verify_platform as platform_runner

spec = importlib.util.spec_from_file_location('queuetie_scoped_runner', ROOT / 'scripts/test.py')
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)

CASE = 'import time, unittest\nclass Case(unittest.TestCase):\n{body}'
PASS = '    def test_ok(self):\n        self.assertTrue(True)\n'


class RealManifestTests(unittest.TestCase):
    def test_every_existing_module_has_exactly_one_maintained_scope(self):
        data, digest = runner.load_scopes(ROOT)
        self.assertEqual(sorted(data['modules']), runner.discovered_modules(ROOT))
        self.assertEqual(len(digest), 64)
        tiers = {tier: sorted(m for m, t in data['modules'].items() if t == tier) for tier in runner.SCOPES}
        self.assertTrue(all(tiers.values()), tiers)
        # Exhaustive packaging/platform qualification is never routine.
        for module in ('test_distribution', 'test_model_release_matrix', 'test_codex_cli'):
            self.assertNotEqual(data['modules'][module], 'routine', module)
        self.assertEqual(data['modules']['test_test_scopes'], 'routine')
        for scope in runner.SCOPES:
            modules, selection = runner.select_scope(ROOT, scope)
            self.assertEqual(selection['complete_scope'], scope == 'release')
            self.assertEqual(bool(selection['coverage_limits']), scope != 'release')
        self.assertEqual(runner.select_scope(ROOT, 'release')[0], runner.discovered_modules(ROOT))


class ReportMigrationTests(unittest.TestCase):
    def test_foundation_consumer_accepts_only_numeric_timing_extensions(self):
        import check_planning_foundations as foundations
        def report(case):
            return dict(schema_version=1, passed=True, complete=True, cases=[case],
                        counts=dict(tests=1, discovered=1, failures=0, errors=0, skipped=0,
                                    expected_failures=0, unexpected_successes=0))
        base = {'id': 'test_a.Case.test_ok', 'outcome': 'passed'}
        for extra in ({}, {'seconds': 0.5, 'setup_seconds': 0}, {'seconds': 2}):
            with self.subTest(extra=extra):
                self.assertEqual(sum(foundations.passing_cases(report({**base, **extra})).values()), 1)
        for extra in ({'seconds': -1}, {'seconds': float('nan')}, {'seconds': True},
                      {'setup_seconds': '1'}, {'detail': 'x'}, {'passed': True}):
            with self.subTest(extra=extra):
                with self.assertRaisesRegex(ValueError, 'malformed per-case'):
                    foundations.passing_cases(report({**base, **extra}))


class FixtureRunnerTests(unittest.TestCase):
    def tree(self, modules, tiers=None, *, script_only=False):
        temporary = tempfile.TemporaryDirectory(prefix='qt runner scopes ')
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name) / 'source'
        (root / 'scripts').mkdir(parents=True)
        (root / 'tests').mkdir()
        (root / 'scripts/test.py').write_bytes((ROOT / 'scripts/test.py').read_bytes())
        for name, body in modules.items():
            (root / 'tests' / (name + '.py')).write_text(CASE.format(body=body))
        if tiers is not None:
            (root / 'tests/scopes.json').write_text(json.dumps({
                'schema_version': 1,
                'scopes': {name: {'purpose': name + ' purpose', 'excludes': 'omits ' + name + ' work'}
                           for name in runner.SCOPES},
                'modules': tiers}))
        return root

    def run_tree(self, root, *args, expected=0, timeout=60):
        report = root.parent / ('report-%d.json' % len(list(root.parent.glob('report-*.json'))))
        env = {k: v for k, v in os.environ.items() if k not in ('PYTHONPATH',)}
        process = subprocess.run([sys.executable, '-B', str(root / 'scripts/test.py'), '--json-report', str(report), *args],
                                 cwd=root.parent, env=env, capture_output=True, text=True, timeout=timeout)
        self.assertEqual(process.returncode, expected, process.stdout + process.stderr)
        return (json.loads(report.read_text()) if report.exists() else None), process

    def events(self, process, name):
        rows = []
        for line in process.stderr.splitlines():
            # Events may follow unittest's unterminated verbose "name ... " text.
            if '{"event"' in line:
                row = json.loads(line[line.index('{"event"'):])
                if row['event'] == name:
                    rows.append(row)
        return rows

    def test_routine_scope_excludes_other_tiers_and_is_not_complete_evidence(self):
        tiers = {'test_fast': 'routine', 'test_slow': 'integration', 'test_package': 'release'}
        root = self.tree({name: PASS for name in tiers}, tiers)
        report, _ = self.run_tree(root, '--scope', 'routine')
        self.assertEqual([c['id'].split('.')[0] for c in report['cases']], ['test_fast'])
        self.assertEqual(report['pattern'], 'scope:routine')
        selection = report['selection']
        self.assertEqual((selection['scope'], selection['tiers'], selection['modules']), ('routine', ['routine'], ['test_fast']))
        self.assertEqual(selection['excluded_modules'], {'integration': 1, 'release': 1})
        self.assertEqual(selection['coverage_limits'], ['omits integration work', 'omits release work'])
        self.assertFalse(selection['complete_scope'])
        self.assertTrue(report['passed'])
        self.assertFalse(platform_runner.suite_passed(report))
        integration, _ = self.run_tree(root, '--scope', 'integration')
        self.assertEqual(integration['selection']['modules'], ['test_fast', 'test_slow'])
        self.assertFalse(platform_runner.suite_passed(integration))

    def test_release_scope_is_complete_discovery_and_accepted(self):
        tiers = {'test_fast': 'routine', 'test_package': 'release'}
        root = self.tree({name: PASS for name in tiers}, tiers)
        report, _ = self.run_tree(root, '--scope', 'release')
        self.assertEqual(report['pattern'], 'test*.py')
        self.assertTrue(report['selection']['complete_scope'])
        self.assertEqual(report['counts']['tests'], 2)
        self.assertTrue(platform_runner.suite_passed(report))
        unscoped, _ = self.run_tree(root)
        self.assertNotIn('selection', unscoped)
        self.assertEqual(unscoped['counts'], report['counts'])
        self.assertTrue(platform_runner.suite_passed(unscoped))

    def test_new_removed_or_misclassified_modules_stop_scoped_runs(self):
        for modules, tiers, needle in (
                ({'test_fast': PASS, 'test_new': PASS}, {'test_fast': 'routine'}, "unclassified=['test_new']"),
                ({'test_fast': PASS}, {'test_fast': 'routine', 'test_gone': 'routine'}, "missing=['test_gone']"),
                ({'test_fast': PASS}, {'test_fast': 'fast'}, "invalid_tier=['test_fast']")):
            with self.subTest(needle=needle):
                root = self.tree(modules, tiers)
                report, process = self.run_tree(root, '--scope', 'release', expected=2)
                self.assertIsNone(report)
                self.assertIn(needle, process.stderr)
                # Complete discovery still runs and finds the unclassified test.
                unscoped, _ = self.run_tree(root)
                self.assertEqual(unscoped['counts']['tests'], len(modules))

    def test_unscoped_runner_needs_no_manifest_and_scope_rejects_pattern(self):
        root = self.tree({'test_fast': PASS})
        report, _ = self.run_tree(root)
        self.assertEqual(report['pattern'], 'test*.py')
        _, process = self.run_tree(root, '--scope', 'routine', expected=2)
        self.assertIn('scopes.json', process.stderr)
        _, process = self.run_tree(root, '--scope', 'routine', '--pattern', 'test_fast.py', expected=2)
        self.assertIn('separate selections', process.stderr)

    def test_case_and_fixture_timings_and_module_events(self):
        body = ('    @classmethod\n    def setUpClass(cls):\n        time.sleep(0.2)\n'
                '    def test_a(self):\n        time.sleep(0.1)\n    def test_b(self):\n        pass\n')
        root = self.tree({'test_timed': body, 'test_other': PASS})
        report, process = self.run_tree(root, '--progress')
        cases = {c['id'].split('.')[-1]: c for c in report['cases']}
        self.assertGreaterEqual(cases['test_a']['seconds'], 0.1)
        self.assertGreaterEqual(cases['test_a']['setup_seconds'], 0.2)
        timing = report['module_timings']['test_timed']
        self.assertEqual(timing['cases'], 2)
        self.assertGreaterEqual(timing['setup_seconds'], 0.2)
        self.assertEqual(set(report['module_timings']), {'test_timed', 'test_other'})
        self.assertEqual([e['module'] for e in self.events(process, 'module')], ['test_other', 'test_timed'])

    def test_heartbeat_names_slow_case_and_slow_fixture_without_failing(self):
        body = ('    @classmethod\n    def setUpClass(cls):\n        time.sleep(1.6)\n'
                '    def test_slow(self):\n        time.sleep(1.6)\n')
        root = self.tree({'test_slow': body})
        report, process = self.run_tree(root, '--heartbeat', '1')
        self.assertTrue(report['passed'])
        beats = self.events(process, 'heartbeat')
        self.assertIn('between cases', {b['phase'] for b in beats})
        self.assertIn(('case', 'test_slow.Case.test_slow'), {(b['phase'], b['test']) for b in beats})

    def test_hang_limit_publishes_partial_report_and_exits(self):
        body = PASS + '    def test_z_hang(self):\n        time.sleep(60)\n'
        root = self.tree({'test_hang': body})
        report, process = self.run_tree(root, '--hang-timeout', '1', '--heartbeat', '0', expected=124, timeout=40)
        self.assertTrue(report['interrupted'])
        self.assertFalse(report['passed'])
        self.assertEqual(report['hang']['test'], 'test_hang.Case.test_z_hang')
        self.assertEqual(report['hang']['phase'], 'case')
        self.assertEqual([c['id'] for c in report['cases']], ['test_hang.Case.test_ok'])
        self.assertIn('test_z_hang', process.stderr)  # thread dump names the stalled frame
        self.assertFalse(platform_runner.suite_passed(report))

    def test_interrupt_keeps_completed_cases_visible(self):
        body = PASS + '    def test_z_interrupt(self):\n        raise KeyboardInterrupt\n'
        root = self.tree({'test_interrupt': body})
        report, _ = self.run_tree(root, expected=130)
        self.assertTrue(report['interrupted'])
        self.assertFalse(report['passed'])
        self.assertEqual([c['id'] for c in report['cases']], ['test_interrupt.Case.test_ok'])
        self.assertFalse(platform_runner.suite_passed(report))

    def test_inherited_ignored_sigint_is_restored_before_tests_run(self):
        # A detached `cmd &` launch ignores SIGINT; children inherit that and
        # interrupt tests fail falsely (observed in the 0.21.0 release run).
        body = ('    def test_interrupts_deliverable(self):\n'
                '        import signal\n'
                '        self.assertIs(signal.getsignal(signal.SIGINT), signal.default_int_handler)\n')
        root = self.tree({'test_signal': body})
        report = root.parent / 'ignored-sigint.json'
        import signal as signals
        process = subprocess.run([sys.executable, '-B', str(root / 'scripts/test.py'), '--json-report', str(report)],
                                 cwd=root.parent, capture_output=True, text=True, timeout=60,
                                 preexec_fn=lambda: signals.signal(signals.SIGINT, signals.SIG_IGN))
        self.assertEqual(process.returncode, 0, process.stdout + process.stderr)
        self.assertIs(json.loads(report.read_text())['restored_ignored_sigint'], True)
        normal, _ = self.run_tree(root)
        self.assertIs(normal['restored_ignored_sigint'], False)

    def test_library_run_suite_keeps_historical_interrupt_behavior(self):
        case = type('Interrupting', (unittest.TestCase,), {'test_x': lambda self: (_ for _ in ()).throw(KeyboardInterrupt())})
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(case)
        with self.assertRaises(KeyboardInterrupt):
            with open(os.devnull, 'w') as stream:
                runner.run_suite(suite, stream=stream, verbosity=0)


if __name__ == '__main__':
    unittest.main()
