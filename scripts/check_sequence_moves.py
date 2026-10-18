#!/usr/bin/env python3
"""Check G25.1 acceptance references and optionally bind a complete recorded suite.

Reference validity alone is not execution evidence. This tool reuses the maintained
full-suite verifier; it neither runs product tests nor changes native task state.
Test-only contract witnesses cannot be relabeled as runtime implementation.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
import json
from pathlib import Path
import sys

from check_planning_foundations import (
    check_suite, discover_tests, file_path, names, need, pointer, read_json,
)
from release_support import digest

DEFAULT_MAP = 'tests/fixtures/sequence_transfers/acceptance-map.json'
TASKS = frozenset({'25.01', '25.02', '25.03', '25.04', '25.05', '25.06'})
DEFERRED_GATES = frozenset({'G26.1', 'G27.1'})
ORACLES = ('test_sequence_transfer_contract.', 'test_planning_disposition_contract.')
AREAS = {
    '25.01': {'request-contract', 'stable-identities', 'membership-algebra', 'typed-refusals'},
    '25.02': {'atomic-publication', 'localized-edits', 'noops-retries', 'freshness-recovery'},
    '25.03': {'whole-graph', 'gate-obligations', 'completed-prefixes', 'joint-units', 'selection'},
    '25.04': {'explicit-companions', 'fresh-commitment', 'history', 'provider-free', 'compound-recovery'},
    '25.05': {'public-cli-api', 'input-streams', 'safe-output', 'help-completion', 'editor-revisions'},
    '25.06': {'connected-workflow', 'installation-modes', 'process-recovery', 'legacy-sequences'},
}
QUALIFICATION_MODES = frozenset(
    'test_sequence_move_qualification_integration.SequenceMoveQualificationInstallationTests.' + name
    for name in ('test_connected_workflow_from_source',
                 'test_connected_workflow_from_fresh_and_reused_launcher',
                 'test_connected_workflow_from_offline_sdist_built_wheel'))


def validate_map(root, document, inventory):
    """Resolve every exact member, coverage area, clause, fixture and unittest ID."""
    need(isinstance(document, dict) and set(document) ==
         {'schema_version', 'task', 'implemented_tasks', 'boundaries', 'requirements'},
         'unexpected acceptance-map fields')
    need(type(document['schema_version']) is int and document['schema_version'] == 1
         and document['task'] == 'G25.1', 'unsupported acceptance-map identity')
    need(set(names(document['implemented_tasks'], 'implemented_tasks')) == TASKS,
         'implemented task scope must be exactly 25.01–25.06')
    boundaries = document['boundaries']
    need(isinstance(boundaries, dict) and set(boundaries) ==
         {'deferred_gates', 'deferred_workflows', 'platform_limits'}, 'explicit boundaries are required')
    need(set(names(boundaries['deferred_gates'], 'deferred_gates')) == DEFERRED_GATES,
         'standalone workflows remain owned by G26.1 and G27.1')
    need(set(names(boundaries['deferred_workflows'], 'deferred_workflows')) ==
         {'standalone-unplanned-authoring', 'standalone-rejection-reconsideration'},
         'standalone workflow boundary changed')
    names(boundaries['platform_limits'], 'platform_limits')
    rows = document['requirements']
    need(isinstance(rows, list) and rows, 'requirements must be a nonempty list')
    seen, resolved = set(), []
    for row in rows:
        need(isinstance(row, dict) and set(row) ==
             {'id', 'areas', 'claim', 'clauses', 'fixtures', 'support_files',
              'contract_tests', 'runtime_tests'}, 'unexpected requirement fields')
        ident = row['id']
        need(isinstance(ident, str) and ident in TASKS and ident not in seen,
             'duplicate, unknown or invalid member requirement')
        seen.add(ident)
        need(isinstance(row['claim'], str) and row['claim'].strip(), 'member claim is empty')
        need(set(names(row['areas'], ident + ' areas')) == AREAS[ident],
             'member omits or changes required areas: ' + ident)
        contract = names(row['contract_tests'], ident + ' contract tests', nonempty=False)
        runtime = names(row['runtime_tests'], ident + ' runtime tests')
        need(all(name.startswith(ORACLES) for name in contract), 'contract-only test classification differs')
        need(not any(name.startswith(ORACLES) for name in runtime),
             'oracle cannot prove runtime implementation')
        need(len(contract + runtime) == len(set(contract + runtime)), 'duplicate member test identity')
        for name in contract + runtime:
            need(name in inventory, 'missing exact test identity: ' + name)
        if ident == '25.01':
            need(contract, '25.01 requires the retained contract witnesses')
        if ident == '25.06':
            need(QUALIFICATION_MODES <= set(runtime), 'qualification must include all three installation modes')
            need(any(name.startswith('test_sequences.') for name in runtime),
                 'qualification must retain legacy sequence regression ownership')
            need(any(name.startswith('test_sequence_move_qualification_recovery.') for name in runtime),
                 'qualification must retain real process recovery ownership')
        clauses = row['clauses']
        need(isinstance(clauses, list) and clauses, 'member needs contract clauses: ' + ident)
        for clause in clauses:
            need(isinstance(clause, dict) and set(clause) == {'path', 'heading'}, 'invalid clause reference')
            heading = clause['heading']
            need(isinstance(heading, str) and heading.startswith('#'), 'clause must name an exact Markdown heading')
            text = file_path(root, clause['path']).read_text(encoding='utf-8')
            need(text.splitlines().count(heading) == 1, 'missing or ambiguous clause: ' + heading)
        fixtures = row['fixtures']
        need(isinstance(fixtures, list) and fixtures, 'member needs retained fixtures: ' + ident)
        for fixture in fixtures:
            need(isinstance(fixture, dict) and set(fixture) == {'path', 'pointer', 'ids'},
                 'invalid fixture reference')
            value = pointer(read_json(file_path(root, fixture['path'])), fixture['pointer'])
            wanted = names(fixture['ids'], ident + ' fixture IDs', nonempty=False)
            if wanted:
                need(isinstance(value, list) and all(isinstance(item, dict) and 'id' in item for item in value),
                     'fixture identity collection is malformed')
                available = names([item['id'] for item in value], 'available fixture IDs')
                need(set(wanted) <= set(available), 'missing fixture identity: ' + ident)
        for name in names(row['support_files'], ident + ' runtime support files'):
            need(name.startswith('tests/') and name.endswith('.py'), 'invalid runtime support file')
            file_path(root, name)
        resolved.append(deepcopy(row))
    need(seen == TASKS, 'acceptance map omits member requirements: ' + ', '.join(sorted(TASKS - seen)))
    return resolved


def check_acceptance(root, *, map_path=None, suite=None, allow_tracker_progress=False):
    root = Path(root).resolve()
    need(root.is_dir(), 'source root is missing')
    path = file_path(root, map_path or DEFAULT_MAP)
    inventory = discover_tests(root)
    document = read_json(path)
    rows = validate_map(root, document, inventory)
    refs = {path.relative_to(root).as_posix()}
    for row in rows:
        refs.update(clause['path'] for clause in row['clauses'])
        refs.update(fixture['path'] for fixture in row['fixtures'])
        refs.update(row['support_files'])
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
    return dict(schema_version=1, task='G25.1', map_valid=True,
                map=path.relative_to(root).as_posix(), inputs_sha256=inputs,
                requirements=rows, evidence=evidence, boundaries=deepcopy(document['boundaries']))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--map', default=DEFAULT_MAP)
    parser.add_argument('--suite', type=Path)
    parser.add_argument('--allow-tracker-progress', action='store_true',
                        help='bind unchanged code/tests/docs and report separately verified native tracker progress')
    parser.add_argument('--output', type=Path, help='write fresh JSON output; never replace retained evidence')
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
        print('sequence move acceptance check failed: ' + str(error), file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
