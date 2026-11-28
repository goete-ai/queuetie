#!/usr/bin/env python3
"""Run bundled unittests; optionally record structured, complete per-case outcomes.

Without --scope, discovery is the complete scope (every tests/test*.py module).
--scope selects a maintained subset from tests/scopes.json; routine and
integration reports name their exclusions and are never complete-suite evidence.
Every case records monotonic timings; progress and heartbeat lines go to stderr.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import faulthandler
import hashlib
import json
import os
from pathlib import Path
import platform
import signal
import sys
import threading
import time
import unittest

SCOPES = ('routine', 'integration', 'release')
SCOPE_FILE = 'tests/scopes.json'


class RecordingResult(unittest.TextTestResult):
    """Keep skipped/expected-failure/subtest outcomes, not just a parsed 'OK' line.

    Cases also carry monotonic timings: ``seconds`` is the case itself and
    ``setup_seconds`` the gap since the previous case ended, which includes
    class/module fixtures and teardown. A monitor may observe ``current``.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.cases = []
        self.origin = time.monotonic()
        self.previous_end = self.origin
        self.current = None
        self.case_started = None
        self.events = None
        self.interrupted = False

    def startTest(self, test):
        now = time.monotonic()
        self.current, self.case_started = test.id(), now
        self.setup_gap = now - self.previous_end
        module = test.id().split('.')[0]
        if self.events is not None and module != getattr(self, 'module', None):
            self.module = module
            self.events('module', module=module, elapsed=round(now - self.origin, 3))
        super().startTest(test)

    def stopTest(self, test):
        if self.interrupted:
            # TestCase.run normally skips doCleanups when KeyboardInterrupt
            # escapes a method or fixture. Keep registered cleanup and its
            # errors in this result before publishing the partial report.
            previous = test._outcome
            test._outcome = unittest.case._Outcome(self)
            try:
                while test._cleanups:
                    try:
                        test.doCleanups()
                    except KeyboardInterrupt:
                        self.stop()
            finally:
                test._outcome = previous
        super().stopTest(test)
        self.previous_end = time.monotonic()
        self.current = None

    def record(self, test, outcome, detail=None):
        now = time.monotonic()
        row = {'id': test.id(), 'outcome': outcome}
        if detail is not None:
            row['detail'] = detail
        if self.case_started is not None:
            row['seconds'] = round(now - self.case_started, 6)
            row['setup_seconds'] = round(getattr(self, 'setup_gap', 0.0), 6)
        self.cases.append(row)

    def addSuccess(self, test):
        super().addSuccess(test)
        self.record(test, 'passed')

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self.record(test, 'failed', self._exc_info_to_string(err, test))

    def addError(self, test, err):
        super().addError(test, err)
        self.record(test, 'error', self._exc_info_to_string(err, test))

    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        self.record(test, 'skipped', reason)

    def addExpectedFailure(self, test, err):
        super().addExpectedFailure(test, err)
        self.record(test, 'expected_failure', self._exc_info_to_string(err, test))

    def addUnexpectedSuccess(self, test):
        super().addUnexpectedSuccess(test)
        self.record(test, 'unexpected_success')

    def addSubTest(self, test, subtest, err):
        super().addSubTest(test, subtest, err)
        if err is not None:
            outcome = 'failed' if issubclass(err[0], test.failureException) else 'error'
            self.record(subtest, outcome, self._exc_info_to_string(err, test))


def interrupted(result):
    result.interrupted = True
    result.stop()


@contextmanager
def interrupt_request(holder):
    """Retain OS SIGINT even when a nested helper catches KeyboardInterrupt.

    Chain active owners (including separately imported runners), then restore
    exactly the previous handler. A caught synthetic exception never calls this
    handler. A library run on another thread cannot own Python signal delivery.
    """
    if threading.current_thread() is not threading.main_thread():
        yield
        return
    previous = signal.getsignal(signal.SIGINT)

    def request(signum, frame):
        holder['interrupted'] = True
        if 'result' in holder:
            interrupted(holder['result'])
        if callable(previous):
            previous(signum, frame)
        elif previous != signal.SIG_IGN:
            signal.default_int_handler(signum, frame)

    signal.signal(signal.SIGINT, request)
    try:
        yield
    finally:
        signal.signal(signal.SIGINT, previous)


class RecordingSuite(unittest.TestSuite):
    """Keep unittest fixtures/cleanups while stopping at cancellation boundaries.

    unittest's default suite only checks shouldStop before fixtures, and bypasses
    final class/module cleanup if KeyboardInterrupt escapes. Use its class
    fixture/error machinery, adding boundaries and finally-based cleanup.
    """

    def class_cleanups(self, cls, result, phase):
        # doClassCleanups may already have collected real errors before SIGINT
        # escaped. Publish them before draining the remaining callbacks.
        for info in getattr(cls, 'tearDown_exceptions', ()):
            self._createClassOrModuleLevelException(
                result, info[1], phase, unittest.util.strclass(cls), info=info)
        cls.tearDown_exceptions = []
        while getattr(cls, '_class_cleanups', None):
            function, args, kwargs = cls._class_cleanups.pop()
            try:
                function(*args, **kwargs)
            except KeyboardInterrupt:
                interrupted(result)
            except Exception as error:
                self._createClassOrModuleLevelException(
                    result, error, phase, unittest.util.strclass(cls))

    def module_cleanups(self, result, phase, module):
        # Record each error immediately: unittest's deferred local error list
        # would be lost if a later module cleanup receives KeyboardInterrupt.
        while unittest.case._module_cleanups:
            function, args, kwargs = unittest.case._module_cleanups.pop()
            try:
                function(*args, **kwargs)
            except KeyboardInterrupt:
                interrupted(result)
            except Exception as error:
                self._createClassOrModuleLevelException(result, error, phase, module)

    def _handleClassSetUp(self, test, result):
        if test.__class__ != getattr(result, '_previousTestClass', None):
            test.__class__.tearDown_exceptions = []
        try:
            super()._handleClassSetUp(test, result)
        except KeyboardInterrupt:
            interrupted(result)
            test.__class__._classSetupFailed = True
            self.class_cleanups(test.__class__, result, 'setUpClass')

    def _tearDownPreviousClass(self, test, result):
        previous = getattr(result, '_previousTestClass', None)
        if previous is None or previous == test.__class__:
            return
        try:
            super()._tearDownPreviousClass(test, result)
        except KeyboardInterrupt:
            interrupted(result)
            self.class_cleanups(previous, result, 'tearDownClass')
        finally:
            result._previousTestClass = None

    def _handleModuleFixture(self, test, result):
        module = test.__class__.__module__
        if module == getattr(result, '_recording_module', None):
            return
        self._handleModuleTearDown(result)
        if result.shouldStop:
            return
        result._recording_module = module
        result._moduleSetUpFailed = False
        setup = getattr(sys.modules.get(module), 'setUpModule', None)
        if setup is not None:
            try:
                setup()
            except KeyboardInterrupt:
                interrupted(result)
                result._moduleSetUpFailed = True
            except Exception as error:
                result._moduleSetUpFailed = True
                self._createClassOrModuleLevelException(result, error, 'setUpModule', module)
            if result._moduleSetUpFailed:
                self.module_cleanups(result, 'setUpModule', module)

    def _handleModuleTearDown(self, result):
        module = getattr(result, '_recording_module', None)
        result._recording_module = None
        if module is None or getattr(result, '_moduleSetUpFailed', False):
            return
        teardown = getattr(sys.modules.get(module), 'tearDownModule', None)
        try:
            if teardown is not None:
                teardown()
        except KeyboardInterrupt:
            interrupted(result)
        except Exception as error:
            self._createClassOrModuleLevelException(result, error, 'tearDownModule', module)
        finally:
            self.module_cleanups(result, 'tearDownModule', module)

    def run(self, result, debug=False):
        top = not getattr(result, '_testRunEntered', False)
        result._testRunEntered = True
        try:
            for index, test in enumerate(self):
                if result.shouldStop:
                    break
                if unittest.suite._isnotsuite(test):
                    self._tearDownPreviousClass(test, result)
                    if result.shouldStop:
                        break
                    self._handleModuleFixture(test, result)
                    if result.shouldStop:
                        break
                    self._handleClassSetUp(test, result)
                    result._previousTestClass = test.__class__
                    if result.shouldStop:
                        break
                    if (getattr(test.__class__, '_classSetupFailed', False)
                            or getattr(result, '_moduleSetUpFailed', False)):
                        continue
                if debug:
                    test.debug()
                else:
                    test(result)
                if self._cleanup:
                    self._removeTestAtIndex(index)
        except KeyboardInterrupt:
            interrupted(result)
        finally:
            if top:
                self._tearDownPreviousClass(None, result)
                self._handleModuleTearDown(result)
                result._testRunEntered = False
        return result


def recording_suite(suite):
    # Keep custom suite implementations; standard loader suites use the guarded
    # fixture boundaries recursively, without changing the cases or their IDs.
    if type(suite) is unittest.TestSuite:
        return RecordingSuite(recording_suite(test) for test in suite)
    return suite


def module_timings(cases):
    """Per-module totals in first-seen order; setup includes fixtures/teardown gaps."""
    modules = {}
    for case in cases:
        if 'seconds' not in case:
            continue
        row = modules.setdefault(case['id'].split('.')[0].split(' ')[0],
                                 dict(cases=0, seconds=0.0, setup_seconds=0.0))
        row['cases'] += 1
        row['seconds'] = round(row['seconds'] + case['seconds'], 6)
        row['setup_seconds'] = round(row['setup_seconds'] + case['setup_seconds'], 6)
    return modules


class Monitor:
    """Heartbeat for slow work and an optional bounded per-phase hang limit.

    A phase is one case or the gap between cases (fixtures/teardown). The
    heartbeat names it while it lasts. On a hang the monitor dumps every
    thread's traceback, lets the caller publish a partial report, and exits 124.
    """

    def __init__(self, result, *, heartbeat, hang_timeout, emit, on_hang):
        self.result, self.heartbeat, self.hang_timeout = result, heartbeat, hang_timeout
        self.emit, self.on_hang = emit, on_hang
        self.stopped = threading.Event()
        self.thread = threading.Thread(target=self.run, name='queuetie-test-monitor', daemon=True)

    def phase(self):
        result = self.result
        if result.current is not None:
            return 'case', result.current, time.monotonic() - result.case_started
        last = result.cases[-1]['id'] if result.cases else None
        return 'between cases', last, time.monotonic() - result.previous_end

    def run(self):
        interval = min(value for value in (self.heartbeat, self.hang_timeout) if value)
        # Poll several times per interval. Polls are aligned to this thread's
        # start, not the phase's, so polling once per interval could skip a
        # phase that ends before two intervals pass (44.11). Dedupe below keeps
        # one beat per elapsed interval.
        while not self.stopped.wait(min(interval / 4, 5.0)):
            kind, name, seconds = self.phase()
            if self.hang_timeout and seconds >= self.hang_timeout:
                self.emit('hang', phase=kind, test=name, seconds=round(seconds, 1),
                          limit=self.hang_timeout)
                faulthandler.dump_traceback(file=sys.stderr, all_threads=True)
                self.on_hang(kind, name, seconds)
                os._exit(124)
            beat = (kind, name, int(seconds // self.heartbeat)) if self.heartbeat else None
            if beat and seconds >= self.heartbeat and beat != getattr(self, 'beat', None):
                self.beat = beat
                self.emit('heartbeat', phase=kind, test=name, seconds=round(seconds, 1))

    def __enter__(self):
        if self.heartbeat or self.hang_timeout:
            self.thread.start()
        return self

    def __exit__(self, *exc):
        self.stopped.set()


def stderr_events(name, **fields):
    print(json.dumps(dict(event=name, at=datetime.now(timezone.utc).isoformat(), **fields),
                     ensure_ascii=True), file=sys.stderr, flush=True)


def summarize(result, discovered, start, *, interrupted=False):
    counts = dict(tests=result.testsRun, discovered=discovered, failures=len(result.failures),
                  errors=len(result.errors), skipped=len(result.skipped),
                  expected_failures=len(result.expectedFailures),
                  unexpected_successes=len(result.unexpectedSuccesses))
    passed = (not interrupted and bool(discovered) and result.wasSuccessful()
              and result.testsRun == discovered)
    complete = passed and not counts['skipped'] and not counts['expected_failures']
    report = dict(schema_version=1, passed=passed, complete=complete, counts=counts,
                  python=platform.python_version(), system=platform.system(),
                  machine=platform.machine(), platform=platform.platform(),
                  executable=sys.executable, finished_at=datetime.now(timezone.utc).isoformat(),
                  seconds=time.monotonic() - start, cases=result.cases,
                  module_timings=module_timings(result.cases))
    if interrupted:
        report.update(interrupted=True, message='Interrupted; no complete suite result is claimed.')
    return report


def run_suite(suite, *, stream=None, verbosity=2, heartbeat=None, hang_timeout=None,
              events=None, on_hang=None, capture_interrupt=False):
    """Run a suite and return its structured report.

    The defaults keep the historical behavior (an interrupt propagates). With
    capture_interrupt, an interrupt returns a partial report marked interrupted.
    An OS cancellation remains requested even if a nested helper consumes its
    exception; caught synthetic KeyboardInterrupt exceptions are ordinary tests.
    """
    discovered = suite.countTestCases()
    suite = recording_suite(suite)
    runner = unittest.TextTestRunner(stream=stream, verbosity=verbosity, resultclass=RecordingResult)
    holder = {}
    original = runner._makeResult

    def make_result():
        result = holder['result'] = original()
        result.events = events
        if holder.get('interrupted'):
            interrupted(result)
        return result
    runner._makeResult = make_result
    start = time.monotonic()
    with interrupt_request(holder):
        try:
            if heartbeat or hang_timeout:
                # The result exists only once run() starts; observe it lazily.
                proxy = _LazyResult(holder)
                def hang(kind, name, seconds):
                    if on_hang and 'result' in holder:
                        on_hang(summarize(holder['result'], discovered, start, interrupted=True), kind, name, seconds)
                with Monitor(proxy, heartbeat=heartbeat, hang_timeout=hang_timeout,
                             emit=events or stderr_events, on_hang=hang):
                    result = runner.run(suite)
            else:
                result = runner.run(suite)
        except KeyboardInterrupt:
            if not capture_interrupt or 'result' not in holder:
                raise
            interrupted(holder['result'])
            result = holder['result']
        cancelled = result.interrupted or holder.get('interrupted', False)
        if cancelled and not capture_interrupt:
            raise KeyboardInterrupt
        return summarize(result, discovered, start, interrupted=cancelled)


class _LazyResult:
    def __init__(self, holder):
        self.holder = holder

    def __getattr__(self, name):
        result = self.holder.get('result')
        if result is None:
            if name == 'current':
                return None
            if name == 'cases':
                return []
            if name == 'previous_end':
                return self.holder.setdefault('created', time.monotonic())
        return getattr(result, name)


def write_report(path, report):
    """Publish a report without leaving a truncated final JSON file."""
    import tempfile
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix='.' + path.name + '-', dir=path.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as stream:
            json.dump(report, stream, ensure_ascii=False, indent=2)
            stream.write('\n')
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def discovered_modules(root):
    return sorted(path.stem for path in (root / 'tests').glob('test*.py') if path.is_file())


def load_scopes(root):
    """Validate the maintained scope manifest against every discovered module.

    Each test module has exactly one tier. A new or removed module makes every
    scoped selection fail until the manifest is reviewed, so nothing is silently
    dropped; unfiltered discovery remains the complete scope regardless.
    """
    path = root / SCOPE_FILE
    raw = path.read_bytes()
    data = json.loads(raw)
    if (type(data) is not dict or data.get('schema_version') != 1
            or set(data.get('scopes', {})) != set(SCOPES) or type(data.get('modules')) is not dict):
        raise ValueError(f'{SCOPE_FILE}: expected schema_version 1 with scopes {", ".join(SCOPES)} and modules')
    for name, row in data['scopes'].items():
        if type(row) is not dict or not isinstance(row.get('purpose'), str) or not isinstance(row.get('excludes'), str):
            raise ValueError(f'{SCOPE_FILE}: scope {name} needs purpose and excludes text')
    invalid = sorted(module for module, tier in data['modules'].items() if tier not in SCOPES)
    discovered = discovered_modules(root)
    unclassified = sorted(set(discovered) - set(data['modules']))
    missing = sorted(set(data['modules']) - set(discovered))
    if invalid or unclassified or missing:
        raise ValueError(f'{SCOPE_FILE} does not account for every test module: '
                         f'unclassified={unclassified} missing={missing} invalid_tier={invalid}')
    return data, hashlib.sha256(raw).hexdigest()


def select_scope(root, scope):
    data, digest = load_scopes(root)
    included = SCOPES[:SCOPES.index(scope) + 1]
    modules = sorted(name for name, tier in data['modules'].items() if tier in included)
    excluded = {tier: sorted(name for name, value in data['modules'].items() if value == tier)
                for tier in SCOPES if tier not in included}
    return modules, dict(scope=scope, tiers=list(included), manifest=SCOPE_FILE, manifest_sha256=digest,
                         modules=modules, excluded_modules={k: len(v) for k, v in excluded.items()},
                         coverage_limits=[data['scopes'][tier]['excludes'] for tier in SCOPES if tier not in included],
                         complete_scope=scope == 'release')


def restore_interrupts():
    """Undo an inherited ignored SIGINT (e.g. a detached `cmd &` launch).

    Interrupt and cancellation tests need Ctrl-C delivery; an ignored SIGINT is
    inherited by every child and would turn them into false failures.
    """
    if signal.getsignal(signal.SIGINT) == signal.SIG_IGN:
        signal.signal(signal.SIGINT, signal.default_int_handler)
        return True
    return False


def main(argv=None):
    restored_interrupts = restore_interrupts()
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--json-report', type=Path, help='write a structured result in addition to the normal log')
    parser.add_argument('--pattern', default='test*.py', help='unittest discovery pattern for focused development')
    parser.add_argument('--scope', choices=SCOPES,
                        help='maintained selection from tests/scopes.json; release equals complete discovery')
    parser.add_argument('--heartbeat', type=float, default=60.0,
                        help='seconds before naming a still-running case or fixture on stderr (0 disables)')
    parser.add_argument('--hang-timeout', type=float, default=0.0,
                        help='if positive, a case or fixture phase longer than this writes a partial report and exits 124')
    parser.add_argument('--progress', action='store_true', help='emit module-start events on stderr')
    args = parser.parse_args(argv)
    if args.scope and args.pattern != 'test*.py':
        parser.error('--scope and --pattern are separate selections; use one')
    if args.heartbeat < 0 or args.hang_timeout < 0:
        parser.error('--heartbeat and --hang-timeout must not be negative')
    # Spawned multiprocessing workers import this module. Never discover tests
    # outside main, or children recursively execute the complete suite.
    root = Path(__file__).resolve().parents[1]
    if args.json_report:
        path = args.json_report.resolve()
        if path == root or path.suffix != '.json':
            parser.error('--json-report must name a JSON file')
        if path.exists():
            parser.error('--json-report already exists; use a new path to preserve previous evidence')
        if root in path.parents and path.relative_to(root).parts[0] not in {'build', 'verification'}:
            parser.error('in-tree reports belong under build/ or verification/, not among source inputs')
    sys.path[:0] = [str(root / 'src'), str(root / 'tests')]
    os.environ['PYTHONPATH'] = str(root / 'src') + os.pathsep + str(root / 'tests')
    selection = None
    if args.scope:
        try:
            modules, selection = select_scope(root, args.scope)
        except (OSError, ValueError) as error:
            parser.error(str(error))

    def publish_hang(report, kind, name, seconds):
        report.update(hang=dict(phase=kind, test=name, seconds=round(seconds, 1), limit=args.hang_timeout))
        finish(report)
        if args.json_report:
            write_report(args.json_report, report)

    def finish(report):
        if selection is None:
            report.setdefault('pattern', args.pattern)
        else:
            # Release equals complete discovery; narrower scopes are labelled so
            # consumers that require the complete pattern reject them.
            report.update(pattern='test*.py' if args.scope == 'release' else 'scope:' + args.scope,
                          selection=selection)
        return report

    loader = unittest.defaultTestLoader
    if args.scope == 'release' or selection is None:
        suite = loader.discover(str(root / 'tests'), pattern=args.pattern)
    else:
        suite = unittest.TestSuite(loader.loadTestsFromName(name) for name in modules)
    if loader.errors:
        print('\n'.join(loader.errors), file=sys.stderr)
    report = run_suite(suite, heartbeat=args.heartbeat or None, hang_timeout=args.hang_timeout or None,
                       events=stderr_events if args.progress else None, on_hang=publish_hang,
                       capture_interrupt=True)
    if report.get('interrupted'):
        finish(report)
        if args.json_report:
            write_report(args.json_report, report)
        return 130
    if selection is None:
        report['pattern'] = args.pattern
    report['restored_ignored_sigint'] = restored_interrupts
    finish(report)
    if args.json_report:
        write_report(args.json_report, report)
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
