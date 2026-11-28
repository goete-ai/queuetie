"""35.03: maintained test scopes, complete accounting, timings and progress.

Fixture trees copy only scripts/test.py, so these checks never run the real
suite. Timing assertions use lower bounds guaranteed by sleep(), not speed limits.
"""
from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time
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

    def test_heartbeat_names_a_phase_that_starts_after_the_monitor(self):
        # 44.11: polls are aligned to the monitor thread's start. Polling once per
        # interval missed a 1.6 s phase that began 0.3 s after the monitor (first
        # poll saw 0.7 s; by the second the phase had ended), which loaded hosts
        # hit in the fixture test below.
        start = time.monotonic() + 0.3
        class Fake:
            cases = []
            @property
            def current(self):
                return 'later.Case.test' if time.monotonic() >= start + 1.6 else None
            previous_end = start
            case_started = start + 1.6
        beats = []
        monitor = runner.Monitor(Fake(), heartbeat=1.0, hang_timeout=None,
                                 emit=lambda kind, **data: beats.append(data), on_hang=None)
        with monitor:
            time.sleep(1.9)
        self.assertEqual([b['phase'] for b in beats], ['between cases'])
        self.assertGreaterEqual(beats[0]['seconds'], 1.0)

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
                '        self.assertNotEqual(signal.getsignal(signal.SIGINT), signal.SIG_IGN)\n'
                '        self.assertTrue(callable(signal.getsignal(signal.SIGINT)))\n')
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


class CancellationTests(unittest.TestCase):
    """Real signals live in bounded subprocesses, never in the owning suite."""

    def tree(self, modules):
        temporary = tempfile.TemporaryDirectory(prefix='qt cancellation ')
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name) / 'source'
        (root / 'scripts').mkdir(parents=True)
        (root / 'tests').mkdir()
        for name in ('test.py', 'release_support.py'):
            (root / 'scripts' / name).write_bytes((ROOT / 'scripts' / name).read_bytes())
        for name, code in modules.items():
            (root / 'tests' / (name + '.py')).write_text(code, encoding='utf-8')
        return root

    def run_tree(self, root, *, expected=130):
        report = root.parent / 'result.json'
        process = subprocess.run([sys.executable, '-B', str(root / 'scripts/test.py'),
                                  '--json-report', str(report), '--heartbeat', '0'],
                                 cwd=root.parent, capture_output=True, text=True, timeout=30)
        self.assertEqual(process.returncode, expected, process.stdout + process.stderr)
        value = json.loads(report.read_text())
        self.assertFalse(value['passed'])
        self.assertFalse(value['complete'])
        self.assertFalse(platform_runner.suite_passed(value))
        self.assertEqual(bool(value.get('interrupted')), expected == 130)
        return value

    def run_code(self, code):
        process = subprocess.run([sys.executable, '-B', '-c', code, str(ROOT / 'scripts')],
                                 capture_output=True, text=True, timeout=30)
        self.assertEqual(process.returncode, 0, process.stdout + process.stderr)

    def test_consumed_signal_preserves_completed_and_failed_cases_without_sentinel(self):
        root = self.tree({'test_signal': '''import signal, unittest
class Case(unittest.TestCase):
    def test_a_pass(self): pass
    def test_b_cancel(self):
        try: signal.raise_signal(signal.SIGINT)
        except KeyboardInterrupt: pass
        self.fail('nested helper reported its interruption')
    def test_z_sentinel(self): raise AssertionError('must not run')
'''})
        report = self.run_tree(root)
        self.assertEqual([c['outcome'] for c in report['cases']], ['passed', 'failed'])
        self.assertEqual(report['counts']['tests'], 2)
        self.assertEqual(report['counts']['discovered'], 3)
        self.assertEqual(report['counts']['failures'], 1)
        self.assertIn('nested helper reported', report['cases'][1]['detail'])

    def test_fixture_boundaries_and_registered_cleanup_survive_one_signal(self):
        template = '''import signal, unittest
from pathlib import Path
LOG = Path(__file__).parents[2] / 'events'
PHASE = {phase!r}
CONSUME = {consume!r}
def mark(name):
    with LOG.open('a') as stream: stream.write(name + '\\n')
def cancel(name):
    mark(name)
    if name == PHASE:
        try: signal.raise_signal(signal.SIGINT)
        except KeyboardInterrupt:
            mark('caught')
            if not CONSUME: raise
def register(add, name):
    mark('registered:' + name)
    add(mark, 'remaining:' + name)
    add(cancel, name)
def setUpModule():
    register(unittest.addModuleCleanup, 'module-cleanup')
    cancel('module-setup')
def tearDownModule(): cancel('module-teardown')
class Case(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        register(cls.addClassCleanup, 'class-cleanup')
        cancel('class-setup')
    @classmethod
    def tearDownClass(cls): cancel('class-teardown')
    def setUp(self):
        register(self.addCleanup, 'case-cleanup')
        cancel('case-setup')
    def tearDown(self): cancel('case-teardown')
    def test_body(self): cancel('case')
'''
        sentinel = "from test_signal import mark\nimport unittest\nclass Sentinel(unittest.TestCase):\n    def test_next(self): mark('SENTINEL')\n"
        for phase in ('case', 'case-setup', 'case-teardown', 'case-cleanup',
                      'class-setup', 'class-teardown', 'class-cleanup',
                      'module-setup', 'module-teardown', 'module-cleanup'):
            for consume in (False, True):
                with self.subTest(phase=phase, consume=consume):
                    root = self.tree({'test_signal': template.format(phase=phase, consume=consume),
                                      'test_zz_sentinel': sentinel})
                    report = self.run_tree(root)
                    events = (root.parent / 'events').read_text().splitlines()
                    self.assertNotIn('SENTINEL', events)
                    self.assertEqual(events.count(phase), 1, events)
                    for event in events:
                        if event.startswith('registered:'):
                            name = event.split(':', 1)[1]
                            self.assertEqual(events.count(name), 1, events)
                            self.assertEqual(events.count('remaining:' + name), 1, events)
                    if phase in ('class-setup', 'module-setup'):
                        self.assertNotIn('case', events)
                    self.assertFalse(any('sentinel' in c['id'] for c in report['cases']))

    def test_cleanup_errors_are_retained_after_a_consumed_signal(self):
        root = self.tree({'test_signal': '''import signal, unittest
class Case(unittest.TestCase):
    def test_cancel(self):
        def cleanup(): raise ValueError('actual cleanup error')
        self.addCleanup(cleanup)
        try: signal.raise_signal(signal.SIGINT)
        except KeyboardInterrupt: pass
    def test_z_sentinel(self): raise AssertionError('must not run')
'''})
        report = self.run_tree(root)
        self.assertEqual(report['counts']['errors'], 1)
        self.assertEqual([c['outcome'] for c in report['cases']], ['error'])
        self.assertIn('actual cleanup error', report['cases'][0]['detail'])

    def test_nested_owners_restore_handlers_and_do_not_leak_cancellation(self):
        self.run_code('''import importlib.util, io, signal, sys, unittest
sys.path.insert(0, sys.argv[1])
import test as runner
spec = importlib.util.spec_from_file_location('separate_runner', sys.argv[1] + '/test.py')
nested = importlib.util.module_from_spec(spec);spec.loader.exec_module(nested)
events = []
def previous(signum, frame): events.append('handler')
signal.signal(signal.SIGINT, previous)
class Inner(unittest.TestCase):
    def test_a_cancel(self): signal.raise_signal(signal.SIGINT)
    def test_z_sentinel(self): events.append('inner-sentinel')
class Outer(unittest.TestCase):
    def test_a_nested(self):
        owner = signal.getsignal(signal.SIGINT)
        report = nested.run_suite(unittest.defaultTestLoader.loadTestsFromTestCase(Inner),
                                  stream=io.StringIO(), capture_interrupt=True)
        assert report['interrupted'] and not report['passed']
        assert signal.getsignal(signal.SIGINT) is owner
    def test_z_sentinel(self): events.append('outer-sentinel')
report = runner.run_suite(unittest.defaultTestLoader.loadTestsFromTestCase(Outer),
                          stream=io.StringIO(), capture_interrupt=True)
assert report['interrupted'] and report['counts']['tests'] == 1
assert events == ['handler'], events
assert signal.getsignal(signal.SIGINT) is previous
class Synthetic(unittest.TestCase):
    def test_a_caught_exception(self):
        try: raise KeyboardInterrupt
        except KeyboardInterrupt: pass
    def test_z_runs(self): events.append('synthetic-sentinel')
try: raise KeyboardInterrupt
except KeyboardInterrupt:
    # A nested run started inside a synthetic exception handler must not
    # mistake the caller's handled exception for its own cancellation.
    report = runner.run_suite(unittest.defaultTestLoader.loadTestsFromTestCase(Synthetic),
                              stream=io.StringIO(), capture_interrupt=True)
assert report['passed'] and report['counts']['tests'] == 2 and not report.get('interrupted')
assert events == ['handler', 'synthetic-sentinel']
assert signal.getsignal(signal.SIGINT) is previous
''')

    def test_cleanup_errors_on_both_sides_of_signal_remain_visible(self):
        for scope in ('case', 'class', 'module'):
            with self.subTest(scope=scope):
                code = '''import signal, unittest
def error(): raise ValueError('retained cleanup failure')
def register(add):
    add(error)
    add(signal.raise_signal, signal.SIGINT)
    add(error)
'''
                if scope == 'module':
                    code += 'def setUpModule(): register(unittest.addModuleCleanup)\n'
                code += 'class Case(unittest.TestCase):\n'
                if scope == 'class':
                    code += '    @classmethod\n    def setUpClass(cls): register(cls.addClassCleanup)\n'
                code += '    def test_body(self): ' + ('register(self.addCleanup)' if scope == 'case' else 'pass') + '\n'
                root = self.tree({'test_signal': code})
                report = self.run_tree(root)
                errors = [c for c in report['cases'] if c['outcome'] == 'error']
                self.assertEqual(report['counts']['errors'], 2, report)
                self.assertEqual(len(errors), 2)
                self.assertTrue(all('retained cleanup failure' in c['detail'] for c in errors))

    def test_default_propagation_exception_and_thread_runs_restore_previous_handler(self):
        self.run_code('''import io, signal, sys, threading, unittest
sys.path.insert(0, sys.argv[1])
import test as runner
previous = signal.getsignal(signal.SIGINT)
cleaned = []
class Cancel(unittest.TestCase):
    def test_cancel(self):
        self.addCleanup(cleaned.append, 'cleaned')
        try: signal.raise_signal(signal.SIGINT)
        except KeyboardInterrupt: pass
try:
    runner.run_suite(unittest.defaultTestLoader.loadTestsFromTestCase(Cancel), stream=io.StringIO())
except KeyboardInterrupt: pass
else: raise AssertionError('library interrupt did not propagate')
assert cleaned == ['cleaned'] and signal.getsignal(signal.SIGINT) is previous
class Explodes(unittest.TestSuite):
    def run(self, result): raise ValueError('custom suite error')
try: runner.run_suite(Explodes(), stream=io.StringIO())
except ValueError: pass
else: raise AssertionError('suite error hidden')
assert signal.getsignal(signal.SIGINT) is previous
class Pass(unittest.TestCase):
    def test_pass(self): pass
reports = []
def run():
    reports.append(runner.run_suite(unittest.defaultTestLoader.loadTestsFromTestCase(Pass), stream=io.StringIO()))
thread = threading.Thread(target=run); thread.start(); thread.join(5)
assert not thread.is_alive() and len(reports) == 1 and reports[0]['passed']
assert signal.getsignal(signal.SIGINT) is previous
signal.signal(signal.SIGINT, signal.SIG_IGN)
run()
assert signal.getsignal(signal.SIGINT) == signal.SIG_IGN
''')

    def test_ordinary_fixture_errors_remain_failures_and_run_following_module(self):
        for phase in ('setUpModule', 'tearDownModule', 'setUpClass', 'tearDownClass'):
            with self.subTest(phase=phase):
                method = "def %s(%s): raise ValueError('ordinary fixture error')\n" % (phase, 'cls' if phase.endswith('Class') else '')
                if phase.endswith('Class'):
                    code = 'import unittest\nclass Case(unittest.TestCase):\n    @classmethod\n    ' + method + '    def test_body(self): pass\n'
                else:
                    code = 'import unittest\n' + method + 'class Case(unittest.TestCase):\n    def test_body(self): pass\n'
                root = self.tree({'test_error': code, 'test_zz_following': CASE.format(body=PASS)})
                report = self.run_tree(root, expected=1)
                self.assertEqual(report['counts']['errors'], 1)
                self.assertTrue(any(c['id'] == 'test_zz_following.Case.test_ok' and c['outcome'] == 'passed'
                                    for c in report['cases']))
                self.assertTrue(any('ordinary fixture error' in c.get('detail', '') for c in report['cases']))

    def test_module_entrypoint_records_interrupted_partial_report(self):
        root = self.tree({'test_signal': '''import signal, unittest
class Case(unittest.TestCase):
    def test_a_pass(self): pass
    def test_b_cancel(self):
        try: signal.raise_signal(signal.SIGINT)
        except KeyboardInterrupt: pass
    def test_z_sentinel(self): raise AssertionError('must not run')
'''})
        output = root.parent / 'module';output.mkdir()
        identifiers = ['test_signal.Case.test_' + name for name in ('a_pass', 'b_cancel', 'z_sentinel')]
        (output / 'plan.json').write_text(json.dumps({'expected': identifiers}))
        process = subprocess.run([sys.executable, '-B', str(ROOT / 'scripts/run_qualification.py'),
            '--root', str(root), '--output', str(output), '--module', 'test_signal'],
            capture_output=True, text=True, timeout=30)
        self.assertEqual(process.returncode, 130, process.stdout + process.stderr)
        report = json.loads((output / 'test_signal.json').read_text())
        self.assertTrue(report['interrupted'])
        self.assertFalse(report['passed'])
        self.assertEqual([c['id'] for c in report['cases']], identifiers[:2])
        self.assertEqual(report['module'], 'test_signal')

    def test_nested_and_standalone_helpers_reap_owned_groups_after_one_signal(self):
        control = '''import json, os, signal, subprocess, sys, threading, time
from pathlib import Path
import release_support as support
BASE = Path(__file__).parents[2]
def control():
    ready, child_ready = BASE / 'ready', BASE / 'child-ready'
    leader = """import json, os, subprocess, sys, time
from pathlib import Path
child = subprocess.Popen([sys.executable, '-c',
    "import os,sys,time;from pathlib import Path;Path(sys.argv[1]).write_text(str(os.getpid()));time.sleep(60)", sys.argv[2]])
Path(sys.argv[1]).write_text(json.dumps(dict(leader=os.getpid(), child=child.pid)))
while not Path(sys.argv[2]).exists(): time.sleep(.01)
Path(sys.argv[3]).touch()
time.sleep(60)
"""
    errors = []
    def interrupt_once():
        deadline = time.monotonic() + 10
        while not ready.exists():
            if time.monotonic() > deadline:
                errors.append('child never reached readiness');return
            time.sleep(.01)
        os.kill(os.getpid(), signal.SIGINT)
    thread = threading.Thread(target=interrupt_once);thread.start()
    try:
        receipt = support.run_process([sys.executable, '-B', '-c', leader,
            str(BASE / 'owned.json'), str(child_ready), str(ready)], cwd=BASE,
            env=support.clean_environment(), log=BASE / 'child.log', timeout=15)
    finally: thread.join(12)
    assert not thread.is_alive() and not errors, errors
    assert receipt['exit_code'] == 130 and receipt['outcome'] == 'interrupted', receipt
    try: os.waitpid(receipt['pid'], os.WNOHANG)
    except ChildProcessError: pass
    else: raise AssertionError('owned leader not reaped')
    assert receipt['log_sha256'] == support.digest((BASE / 'child.log').read_bytes())
    (BASE / 'receipt.json').write_text(json.dumps(receipt))
'''
        fixture = '''import unittest
from control import control
class Case(unittest.TestCase):
    def test_a_pass(self): pass
    def test_b_cancel(self): control()
    def test_z_sentinel(self): raise AssertionError('must not run')
'''
        for nested in (True, False):
            with self.subTest(nested=nested):
                root = self.tree({'test_signal': fixture})
                (root / 'tests/control.py').write_text(control)
                owned = None
                try:
                    if nested:
                        report = self.run_tree(root)
                        self.assertEqual(report['counts']['tests'], 2)
                        self.assertEqual([c['outcome'] for c in report['cases']], ['passed', 'passed'])
                    else:
                        process = subprocess.run([sys.executable, '-B', '-c',
                            'import sys;sys.path[:0]=sys.argv[1:];from control import control;control()',
                            str(root / 'scripts'), str(root / 'tests')],
                            capture_output=True, text=True, timeout=30)
                        self.assertEqual(process.returncode, 0, process.stdout + process.stderr)
                    owned = json.loads((root.parent / 'owned.json').read_text())
                    receipt = json.loads((root.parent / 'receipt.json').read_text())
                    self.assertEqual(receipt['pid'], owned['leader'])
                    self.assertEqual(receipt['process_group'], owned['leader'])
                    self.assertEqual(receipt['exit_code'], 130)
                    self.assertEqual(receipt['outcome'], 'interrupted')
                    def running(pid):
                        state = subprocess.run(['ps', '-o', 'stat=', '-p', str(pid)],
                                               capture_output=True, text=True, timeout=5).stdout.strip()
                        return bool(state and not state.startswith('Z'))
                    deadline = time.monotonic() + 5
                    while any(running(pid) for pid in owned.values()) and time.monotonic() < deadline:
                        time.sleep(.02)
                    self.assertFalse(any(running(pid) for pid in owned.values()), owned)
                finally:
                    marker = root.parent / 'owned.json'
                    if owned is None and marker.exists():
                        owned = json.loads(marker.read_text())
                    if owned:
                        self.assertNotEqual(owned['leader'], os.getpgrp())
                        try: os.killpg(owned['leader'], signal.SIGKILL)
                        except ProcessLookupError: pass


if __name__ == '__main__':
    unittest.main()
