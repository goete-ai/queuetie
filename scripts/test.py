#!/usr/bin/env python3
"""Run bundled unittests; optionally record structured, complete per-case outcomes."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import platform
import sys
import time
import unittest


class RecordingResult(unittest.TextTestResult):
    """Keep skipped/expected-failure/subtest outcomes, not just a parsed 'OK' line."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.cases = []

    def record(self, test, outcome, detail=None):
        row = {'id': test.id(), 'outcome': outcome}
        if detail is not None:
            row['detail'] = detail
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


def run_suite(suite, *, stream=None, verbosity=2):
    discovered = suite.countTestCases()
    runner = unittest.TextTestRunner(stream=stream, verbosity=verbosity, resultclass=RecordingResult)
    start = time.monotonic()
    result = runner.run(suite)
    counts = dict(tests=result.testsRun, discovered=discovered, failures=len(result.failures),
                  errors=len(result.errors), skipped=len(result.skipped),
                  expected_failures=len(result.expectedFailures),
                  unexpected_successes=len(result.unexpectedSuccesses))
    passed = bool(discovered) and result.wasSuccessful() and result.testsRun == discovered
    complete = passed and not counts['skipped'] and not counts['expected_failures']
    return dict(schema_version=1, passed=passed, complete=complete, counts=counts,
                python=platform.python_version(), system=platform.system(),
                machine=platform.machine(), platform=platform.platform(),
                executable=sys.executable, finished_at=datetime.now(timezone.utc).isoformat(),
                seconds=time.monotonic() - start, cases=result.cases)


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


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--json-report', type=Path, help='write a structured result in addition to the normal log')
    parser.add_argument('--pattern', default='test*.py', help='unittest discovery pattern for focused development')
    args = parser.parse_args(argv)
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
    try:
        suite = unittest.defaultTestLoader.discover(str(root / 'tests'), pattern=args.pattern)
        report = run_suite(suite)
        report['pattern'] = args.pattern
    except KeyboardInterrupt:
        report = dict(schema_version=1, passed=False, complete=False, interrupted=True,
                      pattern=args.pattern, message='Interrupted; no complete suite result is claimed.')
        if args.json_report:
            write_report(args.json_report, report)
        return 130
    if args.json_report:
        write_report(args.json_report, report)
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
