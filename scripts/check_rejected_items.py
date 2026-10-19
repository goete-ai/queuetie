#!/usr/bin/env python3
"""Resolve G27.1 requirements and optionally bind a complete recorded test run.

A valid map is not a passing test result. The shared independent suite verifier
checks all discovered cases, processes, logs and frozen inputs. This checker
never executes product tests or changes the tracker. Its own tests and contract
oracles cannot stand in for implemented rejection/reconsideration behavior.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
import json
from pathlib import Path
import sys

from check_planning_foundations import check_suite, discover_tests, file_path, names, need, read_json
from release_support import digest

DEFAULT_MAP = 'tests/fixtures/rejected_items/acceptance-map.json'
TASKS = frozenset({'27.01', '27.02', '27.03', '27.04', '27.05'})
ORACLES = ('test_planning_disposition_contract.', 'test_sequence_transfer_contract.')
# The connected 27.05 lifecycle runs every later member's public workflow in each installation.
CONNECTED = ('test_planning_lifecycle_qualification.', 'test_planning_lifecycle_integration.')
# An area names real runtime owners, not just a free-form label. Exact cases live
# in the maintained map, whose semantic match still requires member review.
AREA_OWNERS = {
    '27.01': {
        'explicit-rejection-and-effects': ('test_rejected_authoring.',),
        'bounded-reasons-and-editors': ('test_rejected_inputs.',),
        'publication-recovery-and-concurrency': ('test_rejected_recovery.',),
        'installation-modes': ('test_rejected_integration.',),
    },
    '27.02': {
        'explicit-reconsideration-and-fresh-placement': ('test_rejected_reconsideration.',),
        'history-and-no-revival': ('test_rejected_reconsideration.',),
        'installation-modes': CONNECTED,
    },
    '27.03': {
        'separate-searchable-register': ('test_rejected_register.',),
        'read-only-safe-output': ('test_rejected_register.',),
        'installation-modes': CONNECTED,
    },
    '27.04': {
        'edits-archives-and-execution': ('test_rejected_lifecycle.',),
        'interchange-and-snapshots': ('test_rejected_lifecycle.',),
        'validation-and-recovery': ('test_rejected_lifecycle.', 'test_rejected_lifecycle_recovery.'),
        'installation-modes': CONNECTED,
    },
    '27.05': {
        'connected-workflow-and-real-refusals': CONNECTED,
        'requirement-map': ('test_planning_lifecycle_acceptance.',),
        'provider-free-positive-controls': ('test_planning_lifecycle_qualification.',),
        'installation-modes': CONNECTED,
    },
}
SCENARIOS = {'27.01': 'tests/rejected_authoring_scenario.py', '27.02': 'tests/planning_lifecycle_scenario.py',
             '27.03': 'tests/planning_lifecycle_scenario.py', '27.04': 'tests/planning_lifecycle_scenario.py',
             '27.05': 'tests/planning_lifecycle_scenario.py'}
_REJECTED = 'test_rejected_integration.RejectedInstallationTests.'
_LIFECYCLE = frozenset({
    'test_planning_lifecycle_qualification.PlanningLifecycleQualificationTests.test_connected_lifecycle_from_source',
    'test_planning_lifecycle_integration.PlanningLifecycleInstallationTests.test_connected_lifecycle_from_fresh_and_reused_launcher',
    'test_planning_lifecycle_integration.PlanningLifecycleInstallationTests.test_connected_lifecycle_from_offline_sdist_built_wheel',
})
INSTALLATIONS = {
    '27.01': frozenset(_REJECTED + name for name in (
        'test_connected_rejection_from_source', 'test_connected_rejection_from_fresh_and_reused_launcher',
        'test_connected_rejection_from_offline_sdist_built_wheel')),
    **{task: _LIFECYCLE for task in ('27.02', '27.03', '27.04', '27.05')},
}
PROVIDER_GUARD = ('test_planning_lifecycle_qualification.PlanningLifecycleQualificationTests.'
                  'test_every_lifecycle_command_under_positive_provider_guards')
NOT_CLOSED = frozenset({'07.01', 'G07.1'})


def validate_map(root, document, inventory):
    """Validate scope, exact clauses, native fixture files and per-area test owners."""
    root = Path(root).resolve()
    need(isinstance(document, dict) and set(document) ==
         {'schema_version', 'task', 'implemented_tasks', 'boundaries', 'requirements'},
         'unexpected acceptance-map fields')
    need(type(document['schema_version']) is int and document['schema_version'] == 1
         and document['task'] == 'G27.1', 'unsupported acceptance-map identity')
    need(set(names(document['implemented_tasks'], 'implemented_tasks')) == TASKS,
         'implemented task scope must be exactly 27.01–27.05')
    boundaries = document['boundaries']
    need(isinstance(boundaries, dict) and set(boundaries) ==
         {'not_closed', 'platform_limits'}, 'explicit boundaries are required')
    need(NOT_CLOSED <= set(names(boundaries['not_closed'], 'not_closed')),
         'unrelated platform gates must stay explicitly open')
    need(not set(boundaries['not_closed']) & (TASKS | {'G27.1'}), 'accepted scope cannot be listed as open')
    names(boundaries['platform_limits'], 'platform_limits')
    rows = document['requirements']
    need(isinstance(rows, list) and rows, 'requirements must be a nonempty list')
    seen, resolved = set(), []
    for row in rows:
        need(isinstance(row, dict) and set(row) ==
             {'id', 'claim', 'clauses', 'fixture_files', 'contract_tests', 'runtime_tests', 'coverage'},
             'unexpected requirement fields')
        ident = row['id']
        need(isinstance(ident, str) and ident in TASKS and ident not in seen,
             'duplicate, unknown or invalid member requirement')
        seen.add(ident)
        need(isinstance(row['claim'], str) and row['claim'].strip(), 'member claim is empty')
        contract = names(row['contract_tests'], ident + ' contract tests', nonempty=False)
        runtime = names(row['runtime_tests'], ident + ' runtime tests')
        need(all(name.startswith(ORACLES) for name in contract), 'contract-only test classification differs')
        need(not any(name.startswith(ORACLES) for name in runtime), 'oracle cannot prove runtime implementation')
        need(len(set(contract + runtime)) == len(contract + runtime), 'duplicate member test identity')
        for name in contract + runtime:
            need(name in inventory, 'missing exact test identity: ' + name)
        coverage = row['coverage']
        need(isinstance(coverage, dict) and set(coverage) == set(AREA_OWNERS[ident]),
             'member omits or changes required coverage areas: ' + ident)
        covered = set()
        for area, owners in AREA_OWNERS[ident].items():
            ids = names(coverage[area], ident + '/' + area)
            need(set(ids) <= set(runtime), 'area must reference declared runtime cases: ' + ident + '/' + area)
            need(all(name.startswith(owners) for name in ids),
                 'area requires its actual runtime owner: ' + ident + '/' + area)
            covered.update(ids)
        need(covered == set(runtime), 'runtime cases must have requirement ownership: ' + ident)
        modules = tuple({prefix for owners in AREA_OWNERS[ident].values() for prefix in owners})
        need(set(runtime) == {name for name in inventory if name.startswith(modules)},
             'member must retain its complete current runtime inventory: ' + ident)
        need(INSTALLATIONS[ident] <= set(coverage['installation-modes']),
             'member must retain source, fresh/reused launcher and verified offline wheel: ' + ident)
        if ident == '27.05':
            need(PROVIDER_GUARD in coverage['provider-free-positive-controls'],
                 'qualification must retain positive provider guard execution')
            need(INSTALLATIONS[ident] <= set(coverage['connected-workflow-and-real-refusals']),
                 'connected workflow must retain installation-specific failure evidence')
        clauses = row['clauses']
        need(isinstance(clauses, list) and clauses, 'member needs contract clauses: ' + ident)
        clause_ids = []
        for clause in clauses:
            need(isinstance(clause, dict) and set(clause) == {'path', 'heading'}, 'invalid clause reference')
            heading = clause['heading']
            need(isinstance(heading, str) and heading.startswith('#'), 'clause must name an exact Markdown heading')
            text = file_path(root, clause['path']).read_text(encoding='utf-8')
            need(text.splitlines().count(heading) == 1, 'missing or ambiguous clause: ' + heading)
            clause_ids.append((clause['path'], heading))
        need(len(clause_ids) == len(set(clause_ids)), 'duplicate clause reference')
        fixtures = names(row['fixture_files'], ident + ' fixture files')
        need(SCENARIOS[ident] in fixtures, 'member must retain its native installation scenario: ' + ident)
        for name in fixtures:
            need(name.startswith('tests/') and name.endswith(('.py', '.json')), 'invalid native fixture file')
            file_path(root, name)
        resolved.append(deepcopy(row))
    need(seen == TASKS, 'acceptance map omits member requirements: ' + ', '.join(sorted(TASKS - seen)))
    return resolved


def check_acceptance(root, *, map_path=None, suite=None, allow_tracker_progress=False):
    root = Path(root).resolve()
    need(root.is_dir(), 'source root is missing')
    path = file_path(root, map_path or DEFAULT_MAP)
    document = read_json(path)
    inventory = discover_tests(root)
    rows = validate_map(root, document, inventory)
    refs = {path.relative_to(root).as_posix()}
    for row in rows:
        refs.update(clause['path'] for clause in row['clauses'])
        refs.update(row['fixture_files'])
        refs.update(inventory[name] for name in row['contract_tests'] + row['runtime_tests'])
    inputs = {name: digest(file_path(root, name).read_bytes()) for name in sorted(refs)}
    evidence = None
    if suite is not None:
        directory = Path(suite)
        if not directory.is_absolute():
            directory = root / directory
        need(directory.is_dir() and not directory.is_symlink(), 'suite directory is missing or linked')  # check_suite canonicalizes ancestors
        evidence = check_suite(root, directory, inventory, allow_tracker_progress=allow_tracker_progress)
        for row in rows:
            row['passed_contract_tests'] = row['contract_tests'][:]
            row['passed_runtime_tests'] = row['runtime_tests'][:]
    else:
        need(not allow_tracker_progress, 'tracker-progress allowance requires actual suite evidence')
    return dict(schema_version=1, task='G27.1', map_valid=True,
                map=path.relative_to(root).as_posix(), inputs_sha256=inputs,
                requirements=rows, evidence=evidence, boundaries=deepcopy(document['boundaries']))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--map', default=DEFAULT_MAP)
    parser.add_argument('--suite', type=Path)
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
        print('rejected items acceptance check failed: ' + str(error), file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
