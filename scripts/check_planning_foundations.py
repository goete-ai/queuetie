#!/usr/bin/env python3
"""Check planning contract references and optionally bind a complete recorded suite.

Static map validity is not execution evidence. A suite binding requires the
maintained recorder's complete module reports, process receipts and logs, exact
current discovery, and the frozen source manifest. This developer tool does not
run tests, modify the tracker, or accept an oracle as public-command execution.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime
import json
import math
from pathlib import Path, PurePosixPath
import sys
import unittest

from release_support import TRACKER_FILES, digest, manifest, unique_object

DEFAULT_MAP = 'tests/fixtures/planning_foundations/contract-map.json'
TASKS = frozenset({'24.01', '24.02', '24.03', '24.04', '24.05'})
AREAS = frozenset({'storage', 'transitions', 'history', 'graph', 'reports',
                   'provider-free', 'snapshots', 'previews', 'stale-inputs',
                   'recovery', 'all-planned', 'withdrawn-scope', 'corruption',
                   'process-barriers', 'installation-modes'})
COUNTS = ('tests', 'discovered', 'failures', 'errors', 'skipped',
          'expected_failures', 'unexpected_successes')
ORACLE = 'test_planning_disposition_contract.'


def need(condition, message):
    if not condition:
        raise ValueError(message)


def file_path(root, name):
    """Require one canonical regular input under its declared root."""
    need(isinstance(name, str) and name and '\\' not in name, 'invalid relative file path')
    relative = PurePosixPath(name)
    need(not relative.is_absolute() and relative.as_posix() == name
         and all(part not in {'.', '..'} for part in relative.parts),
         'noncanonical relative file path: ' + name)
    path = root / name
    need(path.is_file() and path.resolve() == path,
         'missing, nonregular or linked file: ' + name)
    need(root in path.parents, 'file escapes declared root: ' + name)
    return path


def read_json(path):
    try:
        return json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=unique_object,
                          parse_constant=lambda value: (_ for _ in ()).throw(ValueError(value)))
    except (OSError, UnicodeError, ValueError) as error:
        raise ValueError('invalid JSON input: ' + str(path)) from error


def names(value, label, *, nonempty=True):
    need(isinstance(value, list) and (value or not nonempty)
         and all(isinstance(item, str) and item for item in value), label + ' must be a text list')
    need(len(value) == len(set(value)), label + ' contains duplicate identities')
    return value


def pointer(value, location):
    need(isinstance(location, str) and (not location or location.startswith('/')),
         'invalid JSON pointer')
    if not location:
        return value
    for part in location[1:].split('/'):
        need('~' not in part.replace('~0', '').replace('~1', ''), 'invalid JSON pointer escape')
        part = part.replace('~1', '/').replace('~0', '~')
        if isinstance(value, dict):
            need(part in value, 'missing fixture JSON pointer: ' + location)
            value = value[part]
        elif isinstance(value, list):
            need(part.isdecimal() and str(int(part)) == part and int(part) < len(value),
                 'missing fixture JSON pointer: ' + location)
            value = value[int(part)]
        else:
            raise ValueError('missing fixture JSON pointer: ' + location)
    return value


def discover_tests(root):
    """Discover real dynamic unittest identities without executing any case."""
    # Module origins are resolved below; compare them with the canonical root
    # (macOS /var/... temporary roots are /private/var/...).
    root = Path(root).resolve()
    old_path = sys.path[:]
    sys.path[:0] = [str(root / 'src'), str(root / 'tests'), str(root / 'scripts')]
    try:
        loader = unittest.TestLoader()
        suite = loader.discover(str(root / 'tests'), pattern='test*.py')
        need(not loader.errors, 'test discovery failed: ' + '\n'.join(loader.errors))

        def flatten(items):
            for item in items:
                if isinstance(item, unittest.TestSuite):
                    yield from flatten(item)
                else:
                    yield item

        result = {}
        for test in flatten(suite):
            ident = test.id()
            need(ident not in result, 'duplicate discovered test identity: ' + ident)
            module = sys.modules.get(test.__class__.__module__)
            origin = Path(getattr(module, '__file__', '')).resolve()
            need(root / 'tests' in origin.parents, 'test resolves outside captured source: ' + ident)
            relative = origin.relative_to(root).as_posix()
            file_path(root, relative)
            result[ident] = relative
        need(result, 'test discovery is empty')
        return result
    finally:
        sys.path[:] = old_path


def validate_map(root, document, inventory):
    need(isinstance(document, dict) and set(document) ==
         {'schema_version', 'task', 'implemented_tasks', 'boundaries', 'requirements'},
         'unexpected contract-map fields')
    need(type(document['schema_version']) is int and document['schema_version'] == 1
         and document['task'] == '24.06', 'unsupported contract-map identity')
    need(set(names(document['implemented_tasks'], 'implemented_tasks')) == TASKS,
         'implemented task scope must be exactly 24.01–24.05')
    boundaries = document['boundaries']
    need(isinstance(boundaries, dict) and set(boundaries) == {'deferred_owners', 'platform_limits'},
         'explicit deferred ownership and platform limits are required')
    need(set(names(boundaries['deferred_owners'], 'deferred_owners')) == {'25', '26', '27'},
         'public sequence/planning authoring remains deferred')
    names(boundaries['platform_limits'], 'platform_limits')
    rows = document['requirements']
    need(isinstance(rows, list) and rows, 'requirements must be a nonempty list')
    seen, owners, areas, resolved = set(), set(), set(), []
    for row in rows:
        need(isinstance(row, dict) and set(row) ==
             {'id', 'scope', 'owners', 'areas', 'claim', 'clauses', 'fixtures',
              'contract_tests', 'runtime_tests', 'deferred_to'}, 'unexpected requirement fields')
        ident = row['id']
        need(isinstance(ident, str) and ident and ident not in seen, 'duplicate or invalid requirement ID')
        seen.add(ident)
        need(row['scope'] in {'foundation', 'specification-only'}, 'unknown requirement scope: ' + ident)
        need(isinstance(row['claim'], str) and row['claim'].strip(), 'requirement claim is empty')
        row_owners = set(names(row['owners'], ident + ' owners'))
        need(row_owners <= TASKS, 'requirement names an unimplemented owner: ' + ident)
        row_areas = set(names(row['areas'], ident + ' areas', nonempty=False))
        need(row_areas <= AREAS, 'unknown requirement area: ' + ident)
        contract = names(row['contract_tests'], ident + ' contract tests', nonempty=False)
        runtime = names(row['runtime_tests'], ident + ' runtime tests', nonempty=False)
        deferred = set(names(row['deferred_to'], ident + ' deferred owners', nonempty=False))
        need(all(name.startswith(ORACLE) for name in contract), 'contract-only test classification differs')
        need(not any(name.startswith(ORACLE) for name in runtime), 'oracle cannot prove runtime implementation')
        if row['scope'] == 'foundation':
            need(runtime and not deferred, 'foundation requirement needs actual runtime tests: ' + ident)
            owners.update(row_owners)
            areas.update(row_areas)
        else:
            need(contract and not runtime and deferred and deferred <= {'25', '26', '27'},
                 'specification-only work cannot claim runtime coverage: ' + ident)
        tests = contract + runtime
        need(len(tests) == len(set(tests)), 'duplicate requirement test identity: ' + ident)
        for name in tests:
            need(name in inventory, 'missing exact test identity: ' + name)
        clauses = row['clauses']
        need(isinstance(clauses, list) and clauses, 'requirement needs real contract clauses: ' + ident)
        for clause in clauses:
            need(isinstance(clause, dict) and set(clause) == {'path', 'heading'}, 'invalid clause reference')
            heading = clause['heading']
            need(isinstance(heading, str) and heading.startswith('#'), 'clause must name an exact Markdown heading')
            text = file_path(root, clause['path']).read_text(encoding='utf-8')
            need(text.splitlines().count(heading) == 1, 'missing or ambiguous clause: ' + heading)
        fixtures = row['fixtures']
        need(isinstance(fixtures, list) and fixtures, 'requirement needs a real fixture reference: ' + ident)
        for fixture in fixtures:
            need(isinstance(fixture, dict) and set(fixture) == {'path', 'pointer', 'ids'}, 'invalid fixture reference')
            value = pointer(read_json(file_path(root, fixture['path'])), fixture['pointer'])
            wanted = names(fixture['ids'], ident + ' fixture IDs', nonempty=False)
            if wanted:
                need(isinstance(value, list) and all(isinstance(item, dict) and 'id' in item for item in value),
                     'fixture identity collection is malformed')
                available = names([item['id'] for item in value], 'available fixture IDs')
                need(set(wanted) <= set(available), 'missing fixture identity: ' + ident)
        resolved.append(dict(id=ident, scope=row['scope'], owners=row['owners'], areas=row['areas'],
                             contract_tests=contract, runtime_tests=runtime,
                             deferred_to=row['deferred_to']))
    need(owners == TASKS, 'foundation map omits an implemented task')
    need(areas == AREAS, 'foundation map omits required areas: ' + ', '.join(sorted(AREAS - areas)))
    return resolved


# 35.03: scripts/test.py adds optional monotonic per-case timings. They are
# diagnostics, never outcomes; any other extra key is still malformed.
TIMING_FIELDS = frozenset({'seconds', 'setup_seconds'})


def _timing(value):
    return type(value) in (int, float) and math.isfinite(value) and value >= 0


def passing_cases(report):
    need(isinstance(report, dict) and report.get('schema_version') == 1
         and report.get('passed') is True and report.get('complete') is True,
         'suite lacks a complete passing result')
    counts, cases = report.get('counts'), report.get('cases')
    need(isinstance(counts, dict) and set(counts) == set(COUNTS)
         and all(type(counts[key]) is int and counts[key] >= 0 for key in COUNTS),
         'invalid suite outcome counts')
    need(isinstance(cases, list) and cases and all(isinstance(case, dict) and
         set(case) - TIMING_FIELDS == {'id', 'outcome'} and case['outcome'] == 'passed'
         and all(_timing(case[key]) for key in TIMING_FIELDS & set(case)) for case in cases),
         'nonpassing or malformed per-case outcomes')
    ids = names([case['id'] for case in cases], 'recorded test IDs')
    need(counts['tests'] == counts['discovered'] == len(ids)
         and all(counts[key] == 0 for key in COUNTS[2:]), 'incomplete suite accounting')
    return Counter(ids)


def check_suite(root, directory, inventory, *, allow_tracker_progress=False):
    root = Path(root).resolve()
    # The caller may reach the location through an alias (macOS /var); the
    # evidence directory itself and everything read below it must not be links.
    directory = Path(directory)
    need(directory.is_dir() and not directory.is_symlink(), 'suite directory is missing or linked')
    directory = directory.parent.resolve() / directory.name
    read = lambda name: read_json(file_path(directory, name))
    report, plan, qualified = read('report.json'), read('plan.json'), read('qualified-inputs.json')
    ids = passing_cases(report)
    need(report.get('exact_case_accounting') is True and report.get('source_unchanged') is True
         and report.get('interrupted') is False, 'suite capture was incomplete or changed')
    need(isinstance(plan, dict), 'invalid discovery plan')
    expected = names(plan.get('expected'), 'planned test IDs')
    need(ids == Counter(expected) == Counter(inventory.keys()),
         'suite is not the complete current discovered inventory')
    modules = names(plan.get('modules'), 'planned modules')
    grouped = Counter(ident.split('.')[0] for ident in inventory)
    need(set(modules) == set(grouped) and plan.get('counts') == dict(grouped), 'planned module accounting differs')
    current = manifest(root)
    need(isinstance(qualified, dict) and set(qualified) == set(current), 'qualified source membership changed')
    changed = sorted(name for name in current if current[name] != qualified[name])
    allowed = TRACKER_FILES if allow_tracker_progress else frozenset()
    need(not set(changed) - allowed, 'qualified source inputs changed: ' + ', '.join(changed))
    runs = report.get('runs')
    need(isinstance(runs, list) and all(isinstance(row, dict) for row in runs), 'invalid module process receipts')
    need(Counter(row.get('module') for row in runs) == Counter(modules), 'missing or duplicate module process')
    collected = []
    for run in runs:
        module = run['module']
        need(run.get('exit_code') == 0 and type(run.get('exit_code')) is int
             and run.get('outcome') == 'exited' and run.get('report_present') is True,
             'module process did not exit successfully: ' + module)
        need(run.get('report') == module + '.json' and run.get('log') == module + '.log',
             'module report or log identity differs: ' + module)
        need(read(module + '-process.json') == run, 'module receipt differs: ' + module)
        need(digest(file_path(directory, run['log']).read_bytes()) == run.get('log_sha256'),
             'module log changed: ' + module)
        result = read(run['report'])
        found = passing_cases(result)
        need(result.get('module') == module and found == Counter(
             ident for ident in inventory if ident.split('.')[0] == module), 'module cases differ: ' + module)
        try:
            finished = datetime.fromisoformat(result['finished_at'])
            need(finished.utcoffset() is not None, 'module recording time lacks timezone')
        except (KeyError, TypeError, ValueError) as error:
            raise ValueError('module recording time is invalid: ' + module) from error
        need(type(result.get('seconds')) in {int, float} and math.isfinite(result['seconds'])
             and result['seconds'] >= 0, 'module duration is invalid: ' + module)
        collected.extend(result['cases'])
    need(collected == report['cases'], 'aggregate cases differ from retained module outcomes')
    return dict(complete=True, counts=report['counts'], discovered_cases=len(inventory),
                report_sha256=digest(file_path(directory, 'report.json').read_bytes()),
                qualified_inputs_sha256=digest(file_path(directory, 'qualified-inputs.json').read_bytes()),
                allow_tracker_progress=allow_tracker_progress, changed_tracker_inputs=changed)


def check_contract(root, *, map_path=None, suite=None, allow_tracker_progress=False):
    root = Path(root).resolve()
    need(root.is_dir(), 'source root is missing')
    path = file_path(root, map_path or DEFAULT_MAP)
    inventory = discover_tests(root)
    document = read_json(path)
    rows = validate_map(root, document, inventory)
    refs = {path.relative_to(root).as_posix()}
    for row in document['requirements']:
        refs.update(clause['path'] for clause in row['clauses'])
        refs.update(fixture['path'] for fixture in row['fixtures'])
        refs.update(inventory[name] for name in row['contract_tests'] + row['runtime_tests'])
    inputs = {name: digest(file_path(root, name).read_bytes()) for name in sorted(refs)}
    evidence = None
    if suite is not None:
        directory = Path(suite)
        if not directory.is_absolute():
            directory = root / directory
        need(directory.is_dir() and not directory.is_symlink(), 'suite directory is missing or linked')
        evidence = check_suite(root, directory, inventory, allow_tracker_progress=allow_tracker_progress)
        for row in rows:
            row['passed_contract_tests'] = row['contract_tests'][:]
            row['passed_runtime_tests'] = row['runtime_tests'][:]
    else:
        need(not allow_tracker_progress, 'tracker-progress allowance requires actual suite evidence')
    return dict(schema_version=1, task='24.06', map_valid=True,
                map=path.relative_to(root).as_posix(), inputs_sha256=inputs,
                requirements=rows, evidence=evidence, boundaries=document['boundaries'])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--map', default=DEFAULT_MAP)
    parser.add_argument('--suite', type=Path)
    parser.add_argument('--allow-tracker-progress', action='store_true',
                        help='bind unchanged code/tests/docs while reporting separately verified tracker progress')
    parser.add_argument('--output', type=Path, help='save to a fresh JSON output; never replace retained evidence')
    args = parser.parse_args(argv)
    try:
        need(args.output is None or not args.output.exists(), 'use a fresh checker output')
        result = check_contract(args.root, map_path=args.map, suite=args.suite,
                                allow_tracker_progress=args.allow_tracker_progress)
        text = json.dumps(result, ensure_ascii=True, indent=2) + '\n'
        if args.output is not None:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            with args.output.open('x', encoding='utf-8') as stream:
                stream.write(text)
        print(text, end='')
        return 0
    except (OSError, ValueError) as error:
        print('planning foundation check failed: ' + str(error), file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
