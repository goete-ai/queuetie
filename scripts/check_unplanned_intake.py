#!/usr/bin/env python3
"""Resolve G26.1 requirements and optionally bind a complete recorded test run.

A valid map is not a passing test result. The shared independent suite verifier
checks all discovered cases, processes, logs and frozen inputs. This checker
never executes product tests or changes the tracker. Its own tests and contract
oracles cannot stand in for implemented capture/review/commitment behavior.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
import json
from pathlib import Path
import sys

from check_planning_foundations import check_suite, discover_tests, file_path, names, need, read_json
from release_support import digest

DEFAULT_MAP = 'tests/fixtures/unplanned_intake/acceptance-map.json'
TASKS = frozenset({'26.01', '26.02', '26.03', '26.04', '26.05'})
ORACLES = ('test_planning_disposition_contract.', 'test_sequence_transfer_contract.')
# An area names real runtime owners, not just a free-form label. Exact cases live
# in the maintained map, whose semantic match still requires member review.
AREA_OWNERS = {
    '26.01': {
        'identity-and-raw-metadata': ('test_unplanned_capture.',),
        'no-delivery-or-gate-obligation': ('test_unplanned_capture.',),
        'planned-default-and-contradictions': ('test_unplanned_capture.', 'test_unplanned_capture_cli.'),
        'bounded-input-and-provider-policy': ('test_unplanned_capture_cli.',),
        'creation-provenance-and-recovery': ('test_unplanned_creation_recovery.',),
        'adoption-and-legacy-provenance': ('test_unplanned_capture.',),
        'installation-modes': ('test_unplanned_capture_integration.',),
    },
    '26.02': {
        'explicit-withdrawal-and-consent': ('test_unplanned_commitment_cli.',),
        'fresh-placement-and-retries': ('test_unplanned_commitment_cli.',),
        'dependencies-units-and-completed-scope': ('test_unplanned_commitment_cli.',),
        'bounded-public-input-and-forecast': ('test_unplanned_commitment_inputs.', 'test_unplanned_commitment_cli.'),
        'freshness-and-concurrency': ('test_unplanned_commitment_freshness.',),
        'interruption-and-recovery': ('test_unplanned_commitment_recovery.',),
        'installation-modes': ('test_unplanned_commitment_integration.',),
    },
    '26.03': {
        'persistent-review-and-raw-filters': ('test_unplanned_review.',),
        'bounded-pagination': ('test_unplanned_review.',),
        'truthful-overview-and-id-streams': ('test_unplanned_review_cli.',),
        'generated-views-and-snapshots': ('test_unplanned_review_views.',),
        'explicit-exit-and-no-promotion': ('test_unplanned_review.', 'test_unplanned_review_cli.'),
        'installation-modes': ('test_unplanned_review_integration.',),
    },
    '26.04': {
        'edits-notes-and-exact-identities': ('test_unplanned_lifecycle.',),
        'retirement-restoration-and-execution': ('test_unplanned_lifecycle.',),
        'interchange-and-legacy-snapshots': ('test_unplanned_lifecycle_interchange.',),
        'concurrent-editing': ('test_unplanned_lifecycle_freshness.',),
        'provenance-and-interrupted-recovery': ('test_unplanned_lifecycle_recovery.', 'test_unplanned_lifecycle_freshness.'),
        'installation-modes': ('test_unplanned_lifecycle_integration.',),
    },
    '26.05': {
        'connected-workflow-and-real-refusals': ('test_unplanned_qualification_integration.',),
        'all-planned-differential-and-expiry': ('test_unplanned_qualification_differential.',),
        'history-and-no-hidden-promotion': ('test_unplanned_qualification_differential.',),
        'provider-free-positive-controls': ('test_unplanned_qualification_integration.',),
        'installation-modes': ('test_unplanned_qualification_integration.',),
    },
}
MEMBER_NAMES = dict(zip(sorted(TASKS), ('capture', 'commitment', 'review', 'lifecycle', 'qualification')))
INSTALLATIONS = {
    task: frozenset(
        'test_unplanned_' + name + '_integration.Unplanned' + name.title() + 'InstallationTests.' + method
        for method in (
            ('test_complete_connected_workflow_from_source',
             'test_complete_connected_workflow_from_fresh_and_reused_launcher',
             'test_complete_connected_workflow_from_verified_sdist_offline_wheel')
            if task == '26.05' else
            (f'test_connected_{name}_from_source',
             f'test_connected_{name}_from_fresh_and_reused_launcher',
             f'test_connected_{name}_from_offline_sdist_built_wheel')
        )
    ) for task, name in MEMBER_NAMES.items()
}
PROVIDER_GUARD = ('test_unplanned_qualification_integration.UnplannedQualificationInstallationTests.'
                  'test_every_workflow_command_under_positive_provider_guards')


def validate_map(root, document, inventory):
    """Validate scope, exact clauses, native fixture files and per-area test owners."""
    root = Path(root).resolve()
    need(isinstance(document, dict) and set(document) ==
         {'schema_version', 'task', 'implemented_tasks', 'boundaries', 'requirements'},
         'unexpected acceptance-map fields')
    need(type(document['schema_version']) is int and document['schema_version'] == 1
         and document['task'] == 'G26.1', 'unsupported acceptance-map identity')
    need(set(names(document['implemented_tasks'], 'implemented_tasks')) == TASKS,
         'implemented task scope must be exactly 26.01–26.05')
    boundaries = document['boundaries']
    need(isinstance(boundaries, dict) and set(boundaries) ==
         {'deferred_gates', 'deferred_workflows', 'platform_limits'}, 'explicit boundaries are required')
    need(names(boundaries['deferred_gates'], 'deferred_gates') == ['G27.1'],
         'rejection acceptance remains owned by G27.1')
    need(names(boundaries['deferred_workflows'], 'deferred_workflows') ==
         ['public-rejection-and-reconsideration'], 'rejection authoring boundary changed')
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
        if ident == '26.05':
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
        need('tests/unplanned_' + MEMBER_NAMES[ident] + '_scenario.py' in fixtures,
             'member must retain its native installation scenario: ' + ident)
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
    return dict(schema_version=1, task='G26.1', map_valid=True,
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
        print('unplanned intake acceptance check failed: ' + str(error), file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
