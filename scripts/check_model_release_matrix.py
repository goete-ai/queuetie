#!/usr/bin/env python3
"""Audit the frozen model/provider release plan without executing its commands.

The matrix is data, never a task ledger or an execution report. Refreshes require
an intentional reviewed edit; this command has no write/refresh/execute mode.
Only the optional new, outside-source JSON audit report is written.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
MATRIX = 'docs/model-release-matrix.json'
BASELINE = 'ceebf9e62768b9c82e3d92b030b1c9e3484719af'
PROVIDERS = ('codex', 'claude', 'grok', 'kimi', 'deepseek')
GATES = tuple(f'G{n}.1' for n in range(13, 23))

# Minimum, independently maintained regression ownership. The JSON cannot replace
# a required owner with an unrelated, empty or synthetic passing test. Group 23
# commands below are future execution obligations, not prerequisites to this audit.
TASK_MODULES = {
    '13.01': ('model_override_contract',),
    '13.02': ('model_override_storage', 'model_override_storage_integration'),
    '13.03': ('model_authoring', 'model_authoring_integration'),
    '13.04': ('model_lifecycle', 'model_lifecycle_integration'),
    '13.05': ('model_inspection', 'model_inspection_integration'),
    '13.06': ('model_units', 'model_units_integration'),
    '13.07': ('model_publication', 'model_publication_integration'),
    '13.08': ('model_structural_guard', 'model_structural_ownership',
              'model_structural_integration', 'model_structural_runner'),
    '14.01': ('provider_sdk', 'provider_sdk_integration'),
    '14.02': ('provider_results', 'provider_transport', 'provider_results_integration'),
    '14.03': ('provider_worker', 'provider_worker_protocol', 'provider_worker_integration'),
    '14.04': ('provider_limits', 'provider_worker_bounds', 'provider_worker_limits_integration'),
    '14.05': ('provider_resolution', 'provider_resolution_integration'),
    '14.06': ('provider_invocation', 'provider_invocation_integration'),
    '14.07': ('provider_conformance', 'provider_conformance_integration'),
    '14.08': ('provider_runtime_integration', 'provider_runtime_qualification', 'provider_work_bounds'),
    '15.01': ('provider_discovery', 'provider_discovery_integration'),
    '15.02': ('provider_file_locations', 'provider_file_locations_integration'),
    '15.03': ('provider_entry_points', 'provider_entry_points_integration'),
    '15.04': ('provider_registry', 'provider_registry_integration'),
    '15.05': ('provider_trust', 'provider_trust_integration'),
    '15.06': ('provider_configuration', 'provider_configuration_integration'),
    '15.07': ('provider_admin', 'provider_admin_integration'),
    '15.08': ('provider_installation_integration', 'provider_installation_qualification'),
    '16.01': ('model_validation', 'model_validation_integration'),
    '16.02': ('model_resolved_inspection', 'model_resolved_inspection_integration'),
    '16.03': ('model_describe', 'model_describe_integration'),
    '16.04': ('model_checks', 'model_checks_integration'),
    '16.05': ('model_presentation_completion', 'model_presentation_integration', 'model_readline_completion'),
    '16.06': ('model_cli_contract', 'model_cli_contract_integration', 'output_pipes'),
    '16.07': ('model_stale_publication', 'model_stale_publication_integration'),
    '16.08': ('model_cli_workflow', 'model_cli_workflow_integration', 'model_cli_workflow_runner'),
    '22.01': ('bundles', 'first_party_packaging'),
    '22.02': ('provider_acceptance', 'provider_cross_isolation'),
    '22.03': ('five_provider_lifecycle_integration', 'five_provider_concurrency',
              'five_provider_qualification', 'catalogue_snapshot'),
    '22.04': ('first_party_offline', 'first_party_packaging'),
    '22.05': ('model_work_bounds', 'provider_work_bounds', 'provider_worker_bounds', 'provider_invocation'),
    '22.06': ('docs', 'model_documentation'),
    '23.01': ('model_release_matrix',),
    '23.02': (),
    '23.03': ('release_tools',),
    '23.04': ('bundles', 'distribution', 'first_party_packaging'),
    '23.05': ('journal', 'epoch_closure'),
}
for _number, _provider in enumerate(PROVIDERS, 17):
    TASK_MODULES[f'{_number}.01'] = (f'{_provider}_grammar_contract',)
    TASK_MODULES[f'{_number}.02'] = (f'{_provider}_provider', f'{_provider}_provider_integration')
    TASK_MODULES[f'{_number}.03'] = (f'{_provider}_cli',)

GATE_SCRIPTS = {
    'G13.1': 'verify_model_metadata', 'G14.1': 'verify_provider_runtime',
    'G15.1': 'verify_provider_discovery', 'G16.1': 'verify_model_cli',
    **{f'G{n}.1': f'verify_{p}_provider' for n, p in enumerate(PROVIDERS, 17)},
    'G22.1': 'check_model_integration',
}

# Each numbered paragraph/table/code block of the accepted normative sections has
# explicit owners. Historical implementation navigation is context; the entire
# plan is also hashed, so changes there cannot silently escape review.
PLAN_OWNERS = {
    '1': [('13.01', '13.02'), ('13.01', '13.02', '13.03'), ('13.04', '13.05')],
    '2': [('13.06', '22.06'), ('13.06',), ('13.06',), ('13.06', '16.04')],
    '3': [('14.01',), ('14.01',), ('14.01', '14.05', '22.04'), ('14.02', '14.03')],
    '4': [('14.02', '14.05'), ('14.05', '16.02', '16.03'), ('14.06', '22.05')],
    '5': [('22.01',), ('22.01',), ('15.01', '15.08', '22.01', '22.04'),
          ('13.08', '14.08'), ('15.04', '15.05')],
    '6': [('15.02', '15.03', '15.08'), ('15.02', '15.04'),
          ('15.05', '16.07'), ('15.06',)],
    '7': [('13.03', '16.01'), ('16.01',), ('13.05', '16.02', '16.03'),
          ('16.04',), ('15.07', '16.05'), ('16.06',)],
    '8': [('14.03', '14.04', '14.06', '22.05'), ('13.07', '16.07', '22.03')],
    '9': [('17.02', '18.02', '19.02', '20.02', '21.02', '22.01'),
          ('17.01', '18.01', '19.01', '20.01', '21.01', '22.02'),
          ('17.01', '18.01', '19.01', '20.01', '21.01'),
          ('17.01', '18.01', '19.01', '20.01', '21.01'),
          ('17.01', '18.01', '19.01', '20.01', '21.01'),
          ('17.01', '18.01', '19.01', '20.01', '21.01'),
          ('22.06',)],
    '10': [('14.07', '22.01', '22.02', '22.03', '22.05', '22.06'),
           ('22.04', '23.02', '23.03', '23.04'), ('23.01', '23.05')],
    'non-goals': [('13.06', '14.08', '22.04', '22.06')],
}

LIMITATIONS = {
    'offline-not-live': 'Syntax and frozen capability interpretation are not model execution, account access, current service availability, pricing, quality, credentials or a live catalogue. Source research is retained, not refreshed by this audit.',
    'platforms': '07.01/G07.1 remain independent. CI rows and this plan are not evidence. Linux, AST parsing, or an expected version flag cannot establish actual macOS/system-Bash or minimum-Python execution. Record the real interpreter, OS, machine and shell.',
    'containment': 'Workers provide bounded fault containment, not a security sandbox. Cleanup covers the supported original process group; detached/re-sessioned descendants and arbitrary trusted Python are not a universal isolation promise.',
    'trust': 'Portable content digests are not signatures, trust grants or path-bound host artifact fingerprints. Declared dependencies plus the running Python/Queuetie form the runtime scope. Execution evidence must also retain the actual selected candidate, artifact and captured configuration identities.',
    'knowledge': 'Knowledge is dated and bounded; unknown models, aliases and partly established capabilities remain uncertain. Do not refresh sources, expand symbolic aliases or change provider-specific semantics to make a release check pass.',
    'historical': 'Prerequisite completion records are historical agent-reported evidence at their recorded source identities. Valid journal hashes do not independently rerun those tests. Raw verification directories omitted from this input are not claimed inspected or newly passing.',
    'future-release': '23.02–23.05 and G23.1 are planned checks, not executed by matrix validation. The package remains 0.20.1 until the separately owned actual release/version task. This is not whole-project completion.',
    'exact-artifact': 'A source/content pin is not an exact-ZIP execution receipt. Build and test the final immutable artifact in 23.04; keep archive-identifying evidence beside that archive, never inside the bytes it hashes.',
    'performance': 'Call-count, work, memory and output bounds are guards; retained timings are host-scoped observations, not portable speed promises or fixed-duration soak thresholds.',
}


def canonical(value):
    return json.dumps(value, ensure_ascii=True, sort_keys=True, allow_nan=False,
                      separators=(',', ':'))


def digest(data):
    return hashlib.sha256(data).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_json(path):
    def pairs(items):
        value = {}
        for key, child in items:
            require(key not in value, f'duplicate JSON key: {key}')
            value[key] = child
        return value

    def constant(value):
        raise ValueError(f'nonfinite JSON: {value}')

    return json.loads(Path(path).read_text(encoding='utf-8'), object_pairs_hook=pairs,
                      parse_constant=constant)


def source_path(root, relative):
    require(type(relative) is str and bool(relative), 'missing source path')
    parts = PurePosixPath(relative)
    require(not parts.is_absolute() and '..' not in parts.parts and str(parts) == relative
            and '\\' not in relative and '.git' not in parts.parts, 'unsafe source path')
    path = root / relative
    require(path.is_file() and not path.is_symlink() and root in path.resolve().parents,
            f'missing or unsafe source input: {relative}')
    return path


def pin_file(root, relative):
    path = source_path(root, relative)
    data = path.read_bytes()
    return {'path': relative, 'sha256': digest(data), 'size': len(data),
            'mode': '100755' if path.stat().st_mode & 0o111 else '100644'}


def pin_files(root, relatives):
    return [pin_file(root, name) for name in sorted(set(relatives), key=lambda s: s.encode('utf-8'))]


def pin_set(rows):
    return digest(canonical(rows).encode('ascii'))


def task_contracts(root):
    text = source_path(root, 'TASKS.md').read_text(encoding='utf-8')
    pattern = r'^- \[([ x])\] \*\*((?:G)?(?:1[3-9]|2[0-3])\.\d+) — (.+?)\*\*\s*$'
    result = {}
    for match in re.finditer(pattern, text, re.M):
        checked, task, title = match.groups()
        tail = text[match.end():]
        end = re.search(r'^<a id=|^## ', tail, re.M)
        block = tail[:end.start()] if end else tail
        fields = {}
        for field in ('Scope', 'Acceptance criteria', 'Verification', 'Boundaries'):
            found = re.search(r'^\*\*' + re.escape(field) + r'\.\*\* (.*?)(?=^\*\*|\Z)',
                              block, re.M | re.S)
            require(found is not None and found[1].strip(), f'missing {task} {field}')
            fields[field] = found[1].strip()
        metadata = re.search(r'<!-- task: (.+?) -->', block)
        require(metadata is not None, f'missing task metadata: {task}')
        require(task not in result, f'duplicate task: {task}')
        result[task] = {'title': title, 'metadata': json.loads(metadata[1]),
                        'fields': fields, 'complete': checked == 'x'}
    expected = set(TASK_MODULES) | set(GATES) | {'G23.1'}
    require(set(result) == expected, 'unmapped or missing feature task acceptance section')
    return result


def test_methods(path):
    tree = ast.parse(path.read_text(encoding='utf-8'))
    methods = []
    for cls in tree.body:
        if isinstance(cls, ast.ClassDef):
            for node in cls.body:
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith('test_'):
                    body = [item for item in node.body if not (
                        isinstance(item, ast.Expr) and isinstance(item.value, ast.Constant)
                        and isinstance(item.value.value, str))]
                    require(body and not all(isinstance(item, ast.Pass) for item in body),
                            f'placeholder test owner: {path.name}:{cls.name}.{node.name}')
                    methods.append(cls.name + '.' + node.name)
    require(methods and len(methods) == len(set(methods)), f'empty or duplicate test owner: {path.name}')
    return sorted(methods)


def check_catalogue(root):
    checks = {}
    for suffix in sorted({name for names in TASK_MODULES.values() for name in names}):
        module = 'test_' + suffix
        path = 'tests/' + module + '.py'
        checks[module] = {'id': module, 'kind': 'regression', 'execution': 'planned',
                          'cwd': '.', 'argv': ['python3', '-B', 'scripts/test.py', '--pattern', module + '.py'],
                          'inputs': pin_files(root, (path, 'scripts/test.py')),
                          'test_methods': test_methods(source_path(root, path)),
                          'environment': 'POSIX Python >=3.11; Bash/Git and local setuptools/wheel for installation owners; private HOME/TMPDIR; no credentials or network required'}
    for gate, script in GATE_SCRIPTS.items():
        name = 'qualify-' + gate
        checks[name] = {'id': name, 'kind': 'qualification', 'execution': 'planned', 'cwd': '.',
                        'argv': ['python3', '-B', f'scripts/{script}.py', '--output', f'/tmp/qt-model-release-{gate}'],
                        'inputs': pin_files(root, (f'scripts/{script}.py',)),
                        'environment': 'Actual supported POSIX Python/Bash/Git; clean venv, local build backend, private HOME/TMPDIR and fresh external output; source/wrapper/installed workflows; no service access'}
    extras = {
        'generated': (['python3', '-B', '-m', 'queuetie', 'check', '--generated'],
                      'read-only-check', ['src/queuetie/__main__.py'], 'Source import path or installed Queuetie; captured project root; no providers or credentials'),
        'full-suite': (['python3', '-B', 'scripts/test.py', '--json-report', '/tmp/qt-model-release-full.json'],
                       'release-regression', ['scripts/test.py'], '23.02: actual supported POSIX environment, all local build prerequisites, fresh report; do not substitute focused results'),
        'build-bundle': (['python3', '-B', 'scripts/build_bundle.py', '--output', '/tmp/qt-model-release.zip'],
                         'artifact', ['scripts/build_bundle.py', 'scripts/release_support.py'], '23.04: reviewed final versioned candidate, fresh archive path'),
        'verify-bundle': (['python3', '-B', 'scripts/verify_bundle.py', '/tmp/qt-model-release.zip', '--output', '/tmp/qt-model-release-exact'],
                          'artifact', ['scripts/verify_bundle.py', 'scripts/release_support.py'], '23.04: exact built archive; local build prerequisites and non-root POSIX account where possible; external evidence'),
    }
    for row in read_json(source_path(root, 'ci/platforms.json'))['include']:
        extras['platform-' + row['id']] = (
            ['python3', '-B', 'scripts/verify_platform.py', '--output', '/tmp/qt-model-release-' + row['id'],
             '--bash', '/bin/bash', '--expect-python', row['python'], '--expect-system', row['system'],
             '--expect-machine', row['machine']], 'platform', ['scripts/verify_platform.py', 'ci/platforms.json'],
            f"23.03: actual {row['system']}/{row['machine']} Python {row['python']}, /bin/bash on {row['runner']} or equivalent real host; never simulated")
    for name, (argv, kind, files, environment) in extras.items():
        checks[name] = {'id': name, 'kind': kind, 'execution': 'planned', 'cwd': '.', 'argv': argv,
                        'inputs': pin_files(root, files), 'environment': environment}
    return checks


def task_checks(task, checks):
    result = ['test_' + name for name in TASK_MODULES.get(task, ())]
    if task in GATES:
        result += ['qualify-' + task, 'generated']
    if task == '23.02':
        result += ['full-suite']
    if task == '23.03':
        result += sorted(name for name in checks if name.startswith('platform-'))
    if task == '23.04':
        result += ['build-bundle', 'verify-bundle']
    if task in ('23.05', 'G23.1'):
        result += ['generated', 'full-suite', 'verify-bundle']
    require(result and all(name in checks for name in result), f'no executable owner: {task}')
    return sorted(set(result))


def requirements(root, tasks, checks):
    rows = []
    text = source_path(root, 'docs/MODEL-OVERRIDES-PLAN.md').read_text(encoding='utf-8')
    sections = list(re.finditer(r'^## ((?:[1-9]|10)\. [^\n]+|Non-goals)\n(.*?)(?=^## |\Z)', text, re.M | re.S))
    require(len(sections) == len(PLAN_OWNERS), 'missing normative plan section')
    for match in sections:
        heading, content = match.groups()
        number = 'non-goals' if heading == 'Non-goals' else heading.split('.')[0]
        paragraphs = [p for p in re.split(r'\n\s*\n', content.strip()) if not p.startswith('Owners:')]
        require(len(paragraphs) == len(PLAN_OWNERS[number]), f'unmapped paragraph in plan section {number}')
        for i, (paragraph, owners) in enumerate(zip(paragraphs, PLAN_OWNERS[number]), 1):
            ids = sorted({name for owner in owners for name in task_checks(owner, checks)})
            rows.append({'id': f'plan.{number}.{i:02d}', 'source': 'docs/MODEL-OVERRIDES-PLAN.md',
                         'heading': heading, 'text': paragraph, 'sha256': digest(paragraph.encode('utf-8')),
                         'owners': list(owners), 'checks': ids})
    for task, contract in sorted(tasks.items()):
        # Deliberately exclude live completion checkboxes. The daemon may close
        # 23.01 without invalidating the immutable requirement or rewriting this plan.
        identity = {k: v for k, v in contract.items() if k != 'complete'}
        rows.append({'id': 'task.' + task, 'source': 'TASKS.md#todo-' + task.lower().replace('.', '-'),
                     'contract': identity, 'sha256': digest(canonical(identity).encode('ascii')),
                     'checks': task_checks(task, checks)})
    return rows


def gate_records(root, tasks):
    # Use the production strict journal decoder, including exact payload digests,
    # rather than accepting checkbox-only or hand-extracted success labels.
    sys.path.insert(0, str(ROOT / 'src'))
    try:
        from queuetie.journal import read_journal
        from queuetie.errors import TaskError
        try:
            journal = read_journal(source_path(root, 'DONE.md'))
        except TaskError as error:
            raise ValueError(f'invalid prerequisite journal: {error}') from error
    finally:
        sys.path.pop(0)
    state = read_json(source_path(root, 'task-state.json'))
    records = []
    for gate in GATES:
        group = gate[1:].split('.')[0]
        members = sorted(t for t in tasks if t.startswith(group + '.'))
        receipts = []
        for task in [*members, gate]:
            require(tasks[task]['complete'], f'preceding implementation/gate is not complete: {task}')
            require(task not in state['deferrals'], f'preceding task is deferred: {task}')
            history = state['completions'].get(task)
            require(type(history) is list and history, f'missing completion state: {task}')
            latest = history[-1]
            record = journal.by_cycle.get(latest['cycle'])
            require(record is not None and record.task == task and record.digest == latest['digest'],
                    f'completion state/journal mismatch: {task}')
            receipts.append({'task': task, 'cycle': record.cycle, 'payload_sha256': record.digest,
                             'recorded_at': latest['recorded_at'], 'source_commit': latest['head']})
        record = journal.by_task[gate][-1]
        reported = None
        marker = '\nIdentity and decision:\n'
        if marker in record.payload:
            report = json.JSONDecoder().raw_decode(record.payload.split(marker, 1)[1])[0]
            require(report['decision'] == 'complete' and not report['blocker']
                    and not report['failed'] and not report['pending'], f'incomplete recorded gate decision: {gate}')
            reported = {key: report.get(key) for key in ('request_id', 'baseline_commit', 'payload_sha256',
                        'report_sha256', 'verification_exceptions', 'outstanding_acceptance')}
        records.append({'gate': gate, 'evidence_kind': 'historical-agent-completion-not-current-execution',
                        'receipts': receipts, 'recorded_report': reported})
    return records


def provider_pins(root):
    manifest_path = 'tests/fixtures/provider_acceptance/manifest.json'
    corpus = read_json(source_path(root, manifest_path))
    entries = {entry['id']: entry for entry in corpus['providers']}
    require(set(entries) == set(PROVIDERS) | {'demo_tokens', 'demo_json'}, 'incomplete provider/example corpus')
    rows = []
    for provider in PROVIDERS:
        prefix = 'src/queuetie/provider_plugins/'
        data_prefix = prefix + provider + '_data/'
        declaration = prefix + provider + '.provider.json'
        declared = read_json(source_path(root, declaration))
        artifacts = pin_files(root, [prefix + '__init__.py', prefix + provider + '.py', declaration,
                                     *(prefix + name for name in declared['files'])])
        knowledge = read_json(source_path(root, data_prefix + 'capabilities.json'))
        sources = read_json(source_path(root, data_prefix + 'sources.json'))
        require(knowledge['revision'] == sources['review_revision'], f'knowledge/source revision mismatch: {provider}')
        fixture_root = root / 'tests/fixtures' / ('provider_' + provider)
        fixtures = pin_files(root, [p.relative_to(root).as_posix() for p in fixture_root.rglob('*') if p.is_file()])
        cases = read_json(source_path(root, entries[provider]['direct_corpus']))['cases']
        configurations = sorted({canonical(case['config']) for case in cases})
        rows.append({'provider': provider, 'identity': entries[provider]['identity'],
                     'knowledge_revision': knowledge['revision'],
                     'source_observations': [{k: row.get(k) for k in ('id', 'retrieved_on_utc', 'source_revision', 'observation_scope')}
                                             for row in sources['sources']],
                     'artifact_files': artifacts, 'portable_artifact_sha256': pin_set(artifacts),
                     'fixture_files': fixtures, 'fixture_sha256': pin_set(fixtures),
                     'configuration_cases': [{'value': json.loads(value), 'input_sha256': digest(value.encode('ascii'))}
                                              for value in configurations],
                     'corpus_entry': entries[provider],
                     'interpretation_scope': 'frozen-offline-only; neither a live service claim nor an execution receipt'})
    return {'manifest': pin_file(root, manifest_path), 'providers': rows,
            'examples': [entries[p] for p in ('demo_tokens', 'demo_json')]}


def build_matrix(root=ROOT):
    """Derive audit expectations from source + explicit review mappings, without writes.

    Maintainers may use this function in a deliberate matrix revision, followed
    by semantic review and applicable tests. It is not a provider refresh service.
    """
    root = Path(root).resolve()
    tasks = task_contracts(root)
    checks = check_catalogue(root)
    source_names = [p.relative_to(root).as_posix() for p in (root / 'src').rglob('*')
                    if p.is_file() and '__pycache__' not in p.parts and p.suffix not in ('.pyc', '.pyo')
                    and not any(part.endswith('.egg-info') for part in p.parts)]
    source_names += ['pyproject.toml', 'MANIFEST.in', 'requirements.txt', 'requirements-dev.txt',
                     'queuetie', 'scripts/bootstrap.py', 'ci/platforms.json']
    source_files = pin_files(root, source_names)
    execution_names = [p.relative_to(root).as_posix()
                       for directory in ('scripts', 'tests', 'docs/examples')
                       for p in (root / directory).rglob('*')
                       if p.is_file() and p.suffix in ('.py', '.json', '.toml', '.in')
                       and '__pycache__' not in p.parts
                       and not any(part.endswith('.egg-info') for part in p.parts)]
    execution_files = pin_files(root, execution_names)
    return {'schema_version': 1, 'kind': 'release-acceptance-plan', 'baseline_commit': BASELINE,
            'execution_evidence': [],
            'policy': 'Every check is planned. A successful matrix audit validates coverage/identities only; it executes no mapped check and closes no ledger item.',
            'plan_file': pin_file(root, 'docs/MODEL-OVERRIDES-PLAN.md'),
            'source_identity': {'files': source_files, 'sha256': pin_set(source_files),
                                'scope': 'runtime plus build/configuration inputs; portable file-content identity, not a ZIP hash'},
            'execution_inputs': {'files': execution_files, 'sha256': pin_set(execution_files),
                                 'scope': 'maintained Python checks/helpers and data-only fixtures/example configurations; no execution claim'},
            'requirements': requirements(root, tasks, checks),
            'checks': [checks[name] for name in sorted(checks)],
            'provider_knowledge': provider_pins(root),
            'prerequisites': gate_records(root, tasks),
            'limitations': LIMITATIONS}


DRIFT_LIMIT = 8
REFRESH_HINT = ('refresh deliberately with --refresh-candidate and review it '
                '(docs/MODEL-RELEASE-MATRIX.md); never to bless unexecuted results')


def _rows(value, key):
    if type(value) is not list or any(type(row) is not dict or type(row.get(key)) is not str for row in value):
        return None
    return {row[key]: canonical(row) for row in value}


def _changes(retained, current, label):
    """Bounded added/removed/changed names between two keyed row maps."""
    if retained is None or current is None:
        return [f'{label}: malformed']
    names = [('changed', sorted(n for n in set(retained) & set(current) if retained[n] != current[n])),
             ('added', sorted(set(current) - set(retained))),
             ('removed', sorted(set(retained) - set(current)))]
    result = []
    for kind, items in names:
        if items:
            shown = ', '.join(items[:DRIFT_LIMIT]) + (f' (+{len(items) - DRIFT_LIMIT} more)' if len(items) > DRIFT_LIMIT else '')
            result.append(f'{label} {kind}: {shown}')
    return result or [f'{label}: metadata differs']


def drift(key, retained, current):
    """Name what differs in one section so a stale baseline is diagnosable in isolation."""
    if key in ('source_identity', 'execution_inputs') and type(retained) is dict:
        return _changes(_rows(retained.get('files'), 'path'), _rows(current['files'], 'path'), 'files')
    if key == 'plan_file':
        return ['file changed: ' + current['path']]
    if key in ('requirements', 'checks'):
        return _changes(_rows(retained, 'id'), _rows(current, 'id'), key)
    if key == 'prerequisites':
        return _changes(_rows(retained, 'gate'), _rows(current, 'gate'), 'gates')
    if key == 'provider_knowledge' and type(retained) is dict:
        return _changes(_rows(retained.get('providers'), 'provider'), _rows(current['providers'], 'provider'), 'providers')
    return ['value differs']


def audit(matrix, root=ROOT, *, expected=None):
    """Compare a matrix with the plan derived from root.

    ``expected`` lets a caller that already derived the plan for an unchanged
    root reuse it; it must be ``build_matrix(root)`` for the same inputs.
    """
    require(type(matrix) is dict, 'matrix must be an object')
    require(matrix.get('kind') == 'release-acceptance-plan' and matrix.get('execution_evidence') == [],
            'matrix is a plan, not passing execution evidence')
    expected = build_matrix(root) if expected is None else expected
    require(set(matrix) == set(expected), 'unexpected or missing matrix fields; passing claims are not accepted')
    stale = [key for key in expected if canonical(matrix[key]) != canonical(expected[key])]
    if stale:
        details = ' | '.join(key + ': ' + '; '.join(drift(key, matrix[key], expected[key])) for key in stale)
        raise ValueError(f"stale, missing or unsupported matrix {', '.join(stale)} -- {details} -- {REFRESH_HINT}")
    return {'schema_version': 1, 'kind': 'matrix-audit-not-execution', 'matrix_valid': True,
            'matrix_sha256': digest(canonical(matrix).encode('ascii')),
            'requirements': len(matrix['requirements']), 'checks': len(matrix['checks']),
            'prerequisite_gates': list(GATES),
            'source_identity': matrix['source_identity']['sha256'],
            'provider_artifacts': {row['provider']: row['portable_artifact_sha256']
                                   for row in matrix['provider_knowledge']['providers']},
            'mapped_checks_executed': 0, 'release_qualified': False, 'live_service_verified': False}


def refresh_candidate(root, output):
    """Write a reviewable candidate; the plan derivation never contains outcomes.

    The retained matrix and every existing file are left untouched: the caller
    reviews the candidate and replaces docs/model-release-matrix.json in an
    ordinary reviewed change (task 23.04, after the final inputs settle).
    """
    output = Path(output).absolute()
    require(not output.exists() and not output.is_symlink(), 'candidate already exists')
    require(output.resolve() != (root / MATRIX).resolve(), 'candidate cannot replace the retained matrix')
    require(output.parent.is_dir(), 'candidate parent must exist')
    candidate = build_matrix(root)
    require(candidate['execution_evidence'] == [] and all(row['execution'] == 'planned' for row in candidate['checks']),
            'a candidate plan cannot contain execution outcomes')
    with output.open('x', encoding='utf-8') as stream:
        stream.write(json.dumps(candidate, indent=2, ensure_ascii=True) + '\n')
    print(json.dumps({'kind': 'matrix-candidate-not-execution', 'candidate': str(output),
                      'matrix_sha256': digest(canonical(candidate).encode('ascii')),
                      'mapped_checks_executed': 0, 'release_qualified': False}, sort_keys=True))
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--root', type=Path, default=ROOT, help='source tree to audit, never modified')
    parser.add_argument('--matrix', type=Path, help='explicit matrix file; defaults to docs/model-release-matrix.json under root')
    parser.add_argument('--json-report', type=Path, help='new report outside the audited source tree')
    parser.add_argument('--refresh-candidate', type=Path,
                        help='write a freshly derived plan to this new file for review; audits nothing, '
                             'executes nothing and never replaces the retained matrix or a report')
    args = parser.parse_args(argv)
    root = args.root.resolve()
    try:
        if args.refresh_candidate:
            require(not (args.matrix or args.json_report), '--refresh-candidate cannot be combined with an audit')
            return refresh_candidate(root, args.refresh_candidate)
        if args.json_report:
            output = args.json_report.absolute()
            require(not output.exists() and not output.is_symlink(), 'report already exists')
            resolved = output.resolve()
            require(resolved != root and root not in resolved.parents, 'report must be outside the source tree')
            require(output.parent.is_dir(), 'report parent must exist')
        report = audit(read_json(args.matrix or root / MATRIX), root)
        if args.json_report:
            # Exclusive creation protects old receipts even when another writer races.
            with args.json_report.open('x', encoding='utf-8') as stream:
                stream.write(json.dumps(report, indent=2, ensure_ascii=True) + '\n')
        print(json.dumps(report, sort_keys=True))
        return 0
    except (OSError, ValueError, KeyError, TypeError, SyntaxError, RecursionError) as error:
        print(json.dumps({'kind': 'matrix-audit-not-execution', 'matrix_valid': False,
                          'error': str(error), 'mapped_checks_executed': 0}), file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
