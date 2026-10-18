#!/usr/bin/env python3
"""Check the 27.05 requirement map and optionally bind a complete recorded suite.

A valid map is not a passing test result. With ``--suite`` the shared verifier
checks every discovered case, module process, log and frozen input of a complete
``run_qualification.py`` capture. This checker never runs product tests or
changes the tracker, and it does not accept gate G27.1.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
import json
from pathlib import Path
import sys

from check_planning_foundations import check_suite, discover_tests, file_path, names, need, read_json
from release_support import digest

DEFAULT_MAP = 'tests/fixtures/planning_lifecycle/acceptance-map.json'
REQUIREMENTS = (
    'connected-workflow', 'unplanned-planned-both-directions', 'rejected-both-directions',
    'no-off-plan-membership', 'no-recommendation-or-resurrection', 'review-versus-rejected',
    'identity-and-evidence', 'public-cli-help-and-json', 'installation-modes',
    'process-barriers-and-fault-injection', 'invalid-dependents-closed-gates-mixed-units',
    'generated-views-and-unrelated-history', 'all-planned-differential-and-empty-queue', 'provider-free',
)
QUALIFICATION = 'test_planning_lifecycle_qualification.PlanningLifecycleQualificationTests.'
INSTALLATION = 'test_planning_lifecycle_integration.PlanningLifecycleInstallationTests.'
SOURCE = QUALIFICATION + 'test_connected_lifecycle_from_source'
GUARDED = QUALIFICATION + 'test_every_lifecycle_command_under_positive_provider_guards'
MODES = frozenset({SOURCE, INSTALLATION + 'test_connected_lifecycle_from_fresh_and_reused_launcher',
                   INSTALLATION + 'test_connected_lifecycle_from_offline_sdist_built_wheel'})
# Requirements the connected scenario itself exercises must name it, not only focused owners.
CONNECTED = frozenset(REQUIREMENTS) - {'provider-free'}


def validate_map(document, inventory):
    need(isinstance(document, dict) and set(document) == {'schema_version', 'task', 'boundaries', 'requirements'},
         'unexpected acceptance-map fields')
    need(type(document['schema_version']) is int and document['schema_version'] == 1 and
         document['task'] == '27.05', 'unsupported acceptance-map identity')
    boundaries = document['boundaries']
    need(isinstance(boundaries, dict) and set(boundaries) == {'closes', 'not_closed', 'limits'},
         'explicit boundaries are required')
    need(names(boundaries['closes'], 'closes') == ['27.05'], 'the map may only qualify 27.05')
    need({'G27.1', '07.01'} <= set(names(boundaries['not_closed'], 'not_closed')),
         'the feature gate and platform rows must stay explicitly open')
    names(boundaries['limits'], 'limits')
    rows = document['requirements']
    need(isinstance(rows, list), 'requirements must be a list')
    need([row.get('id') if isinstance(row, dict) else None for row in rows] == list(REQUIREMENTS),
         'requirements must be exactly the 27.05 acceptance clauses, in order')
    resolved = []
    for row in rows:
        need(set(row) == {'id', 'claim', 'tests'}, 'unexpected requirement fields: ' + row['id'])
        need(isinstance(row['claim'], str) and row['claim'].strip(), 'empty claim: ' + row['id'])
        tests = names(row['tests'], row['id'] + ' tests')
        for name in tests:
            need(name in inventory, 'missing exact test identity: ' + name)
        if row['id'] in CONNECTED:
            need(SOURCE in tests, 'requirement must name the connected scenario: ' + row['id'])
        resolved.append(deepcopy(row))
    by_id = {row['id']: set(row['tests']) for row in resolved}
    need(MODES <= by_id['installation-modes'], 'source, launcher and offline wheel modes are all required')
    need(GUARDED in by_id['provider-free'], 'provider-free execution needs the positive-control run')
    return resolved


def check_acceptance(root, *, map_path=None, suite=None, allow_tracker_progress=False):
    root = Path(root).resolve()
    need(root.is_dir(), 'source root is missing')
    path = file_path(root, map_path or DEFAULT_MAP)
    inventory = discover_tests(root)
    rows = validate_map(read_json(path), inventory)
    refs = {path.relative_to(root).as_posix(), 'tests/planning_lifecycle_scenario.py'}
    refs.update(inventory[name] for row in rows for name in row['tests'])
    inputs = {name: digest(file_path(root, name).read_bytes()) for name in sorted(refs)}
    evidence = None
    if suite is not None:
        directory = Path(suite)
        if not directory.is_absolute():
            directory = root / directory
        evidence = check_suite(root, directory, inventory, allow_tracker_progress=allow_tracker_progress)
        for row in rows:
            row['passed_tests'] = row['tests'][:]
    else:
        need(not allow_tracker_progress, 'tracker-progress allowance requires actual suite evidence')
    return dict(schema_version=1, task='27.05', map_valid=True, map=path.relative_to(root).as_posix(),
                inputs_sha256=inputs, requirements=rows, evidence=evidence,
                boundaries=read_json(path)['boundaries'])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--map', default=DEFAULT_MAP)
    parser.add_argument('--suite', type=Path, help='complete run_qualification.py output directory')
    parser.add_argument('--allow-tracker-progress', action='store_true',
                        help='allow separately verified native tracker progression, never changed code/tests/docs')
    parser.add_argument('--output', type=Path, help='fresh JSON report; never replace retained evidence')
    args = parser.parse_args(argv)
    try:
        need(args.output is None or not args.output.exists(), 'use a fresh checker output')
        result = check_acceptance(args.root, map_path=args.map, suite=args.suite,
                                  allow_tracker_progress=args.allow_tracker_progress)
        text = json.dumps(result, ensure_ascii=True, indent=2) + '\n'
        if args.output is not None:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            with args.output.open('x', encoding='utf-8') as stream:
                stream.write(text)
        print(text, end='')
        return 0
    except (OSError, ValueError) as error:
        print('planning lifecycle acceptance check failed: ' + str(error), file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
