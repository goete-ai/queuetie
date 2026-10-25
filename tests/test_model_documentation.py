"""Task 22.06: maintained contracts and verbatim source/installed examples.

Uses only stdlib plus the locally provisioned setuptools build backend. No vendor
packages, credentials, network, dependency updates or live models are required.
Builds and authoring are confined to disposable, user-owned directories.
"""
from __future__ import annotations

import ast
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tarfile
import tempfile
import unittest
import zipfile

from queuetie.provider_results import OUTCOME_REASONS

ROOT = Path(__file__).resolve().parents[1]
PROVIDERS = ('codex', 'claude', 'grok', 'kimi', 'deepseek')
REQUIRED_CAPABILITIES = frozenset('''native-storage lifecycle raw-inspection
unit-policy publication structural-integration sdk results workers resolution
invocation conformance runtime-integration discovery registry trust configuration
administration discovery-installation authoring-policy resolved-inspection
explicit-checks presentation-contract publication-freshness cli-integration
codex-grammar claude-grammar grok-grammar kimi-grammar deepseek-grammar
five-provider-packaging cross-provider-isolation five-provider-lifecycle
offline-installation bounded-work documentation-executor'''.split())
REQUIRED_TASKS = ({f'{group:02d}.{item:02d}' for group in range(13, 17)
                   for item in range(1, 9)}
                  | {f'{group:02d}.{item:02d}' for group in range(17, 22)
                     for item in range(1, 4)}
                  | {f'22.{item:02d}' for item in range(1, 7)})
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


def blocks(path, language):
    """Read the documentation itself, not a separately maintained command copy."""
    return re.findall(r'^```' + re.escape(language) + r'\n(.*?)^```\s*$',
                      path.read_text(encoding='utf-8'), flags=re.M | re.S)


def audit_crosswalk(text, root=ROOT):
    rows = re.findall(r'^\| `([^`]+)` \| (.+)$', text, flags=re.M)
    ids = [key for key, _ in rows]
    if len(ids) != len(set(ids)) or set(ids) != REQUIRED_CAPABILITIES:
        raise ValueError('Missing, duplicate or unsupported capability row')
    all_tasks = set()
    task_text = (root / 'TASKS.md').read_text(encoding='utf-8')
    for capability, row in rows:
        cells = row.split(' | ')
        if len(cells) != 4:
            raise ValueError(f'Incomplete coverage row: {capability}')
        owners = re.findall(r'\[(\d+\.\d+)\]\(\.\./TASKS.md#todo-(\d+-\d+)\)', cells[1])
        if not owners:
            raise ValueError(f'No task owner: {capability}')
        for owner, anchor in owners:
            if anchor != owner.replace('.', '-') or f'id="todo-{anchor}"' not in task_text:
                raise ValueError(f'Stale task owner: {owner}')
            all_tasks.add(owner)
        contracts = re.findall(r'\[[^\]]+\]\(([^)]+)\)', cells[2])
        tests = re.findall(r'\[[^\]]+\]\(\.\./tests/(test_[^)]+\.py)\)', cells[3])
        if not contracts or not tests:
            raise ValueError(f'No contract or executable test: {capability}')
        for contract in contracts:
            target = (root / 'docs' / contract.split('#', 1)[0]).resolve()
            if not target.is_relative_to(root) or not target.is_file():
                raise ValueError(f'Stale contract: {contract}')
        for name in tests:
            target = root / 'tests' / name
            if not target.is_file():
                raise ValueError(f'Stale test: {name}')
            tree = ast.parse(target.read_text(encoding='utf-8'))
            if not any(isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                       and node.name.startswith('test_') for node in ast.walk(tree)):
                raise ValueError(f'No executable tests in {name}')
    if all_tasks != REQUIRED_TASKS:
        raise ValueError('Missing or unsupported implementation owner')
    return len(rows), len(all_tasks)


def load_executor():
    spec = importlib.util.spec_from_file_location(
        'documented_model_executor', ROOT / 'docs/examples/model_executor.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def fixture_report(provider='codex'):
    # Explicitly a consumer fixture, never evidence of a real CLI execution.
    request = {'provider': provider, 'spec': 'literal-model'}
    return {'schema_version': 1, 'command': 'status', 'ok': True, 'exit_code': 0,
            'data': {'task': '01.01', 'model_override': request,
                     'model_resolution': {
                         'status': 'valid', 'reason': None, 'validation_scope': 'local',
                         'plugin': {'provider': provider, 'api_version': 1, 'version': '1.0'},
                         'description_schema': f'queuetie.{provider}.model.v1',
                         'description': {'schema': f'queuetie.{provider}.model.v1',
                                         'provider': provider, 'raw_spec': request['spec'],
                                         'requested': {'model': 'literal-model'},
                                         'documented_defaults': {'never': 'apply'}},
                         'provenance': {'source': 'bundled'}, 'diagnostics': []}}}


class ModelDocumentationContractsTests(unittest.TestCase):
    def test_feature_to_task_test_crosswalk_is_complete(self):
        count, owners = audit_crosswalk((ROOT / 'docs/MODEL-COVERAGE.md').read_text())
        self.assertEqual(count, 36)
        self.assertEqual(owners, 53)

    def test_crosswalk_omission_and_stale_target_controls(self):
        text = (ROOT / 'docs/MODEL-COVERAGE.md').read_text()
        mutations = [re.sub(r'^\| `native-storage`[^\n]+\n', '', text, flags=re.M),
                     text.replace('test_model_override_contract.py', 'test_missing_documentation.py'),
                     text.replace('todo-22-06', 'todo-22-99'),
                     text.replace('MODEL-AUTHORING.md', 'MISSING-AUTHORING.md'),
                     text + '\n' + next(line for line in text.splitlines()
                                        if line.startswith('| `native-storage`'))]
        for changed in mutations:
            with self.subTest(change=hashlib.sha256(changed.encode()).hexdigest()):
                with self.assertRaises(ValueError):
                    audit_crosswalk(changed)

    def test_reason_registry_and_five_schema_links_match_source(self):
        text = (ROOT / 'docs/PROVIDER-RESULTS.md').read_text()
        registry = text.split('<!-- plugin-error-reasons:start -->')[1].split(
            '<!-- plugin-error-reasons:end -->')[0]
        reasons = re.findall(r'`([a-z_]+)`', registry)
        self.assertEqual(len(reasons), len(set(reasons)))
        self.assertEqual(set(reasons), OUTCOME_REASONS['plugin_error'])
        for status, allowed in OUTCOME_REASONS.items():
            self.assertIn(f'`{status}`', text)
            for reason in allowed - {None}:
                self.assertIn(f'`{reason}`', text)
        guide = (ROOT / 'docs/NATIVE-MODELS.md').read_text()
        for provider in PROVIDERS:
            with self.subTest(provider=provider):
                schema_path = f'src/queuetie/provider_plugins/{provider}_data/description-schema.json'
                schema = json.loads((ROOT / schema_path).read_text())
                identity = f'queuetie.{provider}.model.v1'
                self.assertEqual(schema['properties']['schema']['const'], identity)
                self.assertEqual(schema['properties']['provider']['const'], provider)
                self.assertIn(f'[`{identity}`](../{schema_path})', guide)
                self.assertIn(f'(PROVIDER-{provider.upper()}-GRAMMAR.md)', guide)
                self.assertEqual(load_executor().SCHEMAS[provider], identity)

    def test_public_contracts_link_to_current_guides(self):
        expected = {
            'README.md': ('docs/NATIVE-MODELS.md', 'docs/CONFIG.md', 'docs/MODEL-COVERAGE.md'),
            'CHANGELOG.md': ('22.06', 'docs/NATIVE-MODELS.md'),
            'docs/FORMAT.md': ('NATIVE-MODELS.md',),
            'docs/CLI-CONTRACT.md': ('NATIVE-MODELS.md', 'MODEL-EXECUTOR-CONTRACT.md'),
            'docs/CONFIG.md': ('PROVIDER-CONFIGURATION.md', 'PROVIDER-TRUST.md'),
            'docs/DISCOVERY.md': ('CONFIG.md',),
            'docs/PROVIDER-DISCOVERY.md': ('NATIVE-MODELS.md',),
            'docs/PROVIDER-TRUST.md': ('PROVIDER-AUTHORING.md',),
            'docs/PRODUCT.md': ('MODEL-COVERAGE.md',),
            'docs/LIFECYCLE.md': ('NATIVE-MODELS.md',),
            'docs/PROVIDER-API.md': ('PROVIDER-AUTHORING.md',),
            'docs/PROVIDER-AUTHORING.md': ('examples/providers/entry-point/README.md',),
            'docs/MODEL-EXECUTOR-CONTRACT.md': ('examples/model_executor.py',),
        }
        for name, values in expected.items():
            for value in values:
                with self.subTest(document=name, value=value):
                    self.assertTrue(value in (ROOT / name).read_text(encoding='utf-8'),
                                    f'{name}: missing navigation target {value}')
        self.assertEqual(len(blocks(ROOT / 'docs/NATIVE-MODELS.md', 'bash')), 3)
        self.assertEqual(len(blocks(ROOT / 'docs/PROVIDER-AUTHORING.md', 'bash')), 2)
        self.assertEqual(len(blocks(ROOT / 'docs/CONFIG.md', 'toml')), 1)


class DocumentedExecutorTests(unittest.TestCase):
    def setUp(self):
        self.executor = load_executor()

    def review(self, report):
        return self.executor.review_report(json.dumps(report).encode())

    def test_five_provider_requests_are_observations_not_authorization(self):
        for provider in PROVIDERS:
            report = fixture_report(provider)
            raw = json.dumps(report).encode()
            result = self.executor.review_report(raw)
            self.assertEqual(result['decision'], 'review_required')
            self.assertFalse(result['execution_authorized'])
            self.assertEqual(result['observation_sha256'], hashlib.sha256(raw).hexdigest())
            self.assertEqual(result['requested_controls'], {'model': 'literal-model'})
            self.assertEqual(result['model_override'], report['data']['model_override'])
            self.assertNotIn('never', result['requested_controls'])
            self.assertNotIn('effective_settings', result)

    def test_delegation_and_every_nonvalid_explicit_status(self):
        report = fixture_report()
        resolution = report['data']['model_resolution']
        resolution.update(plugin=None, description_schema=None, description=None)
        for status in ('unchecked', 'unvalidated', 'invalid', 'plugin_error'):
            resolution.update(status=status, reason=sorted(OUTCOME_REASONS[status])[0])
            result = self.review(report)
            self.assertEqual(result['decision'], 'refuse')
            self.assertFalse(result['execution_authorized'])
            self.assertEqual(result['status'], status)
        report['data']['model_override'] = None
        resolution.update(status='not_applicable', reason='no_override')
        self.assertEqual(self.review(report)['decision'], 'delegate')

    def test_incomplete_mismatched_unknown_and_hostile_reports_fail_closed(self):
        mutations = []
        def mutate(path, value):
            data = fixture_report()
            node = data
            for part in path[:-1]:
                node = node[part]
            node[path[-1]] = value
            mutations.append(data)
        for path, value in [
            (('schema_version',), True), (('schema_version',), 2),
            (('command',), 'plan'), (('ok',), False), (('exit_code',), False),
            (('data',), []), (('data', 'task'), None),
            (('data', 'model_resolution'), None),
            (('data', 'model_resolution', 'status'), []),
            (('data', 'model_resolution', 'status'), 'future'),
            (('data', 'model_resolution', 'validation_scope'), 'remote'),
            (('data', 'model_resolution', 'description_schema'), 'future.v2'),
            (('data', 'model_resolution', 'plugin', 'provider'), 'other'),
            (('data', 'model_resolution', 'plugin', 'api_version'), True),
            (('data', 'model_resolution', 'description', 'raw_spec'), 'different'),
            (('data', 'model_resolution', 'description', 'requested'), []),
            (('data', 'model_resolution', 'provenance', 'source'), []),
            (('data', 'model_resolution', 'diagnostics'), [{'severity': []}]),
            (('data', 'model_resolution', 'diagnostics'), [{'severity': 'error'}]),
            (('data', 'model_override'), None),
            (('data', 'model_override', 'provider'), 'unknown'),
        ]:
            mutate(path, value)
        missing = fixture_report(); del missing['data']['model_override']; mutations.append(missing)
        for data in mutations:
            with self.subTest(document=data):
                with self.assertRaises(ValueError):
                    self.review(data)
        for raw in (b'{', b'{"ok":true,"ok":true}', b'NaN', b'\xff',
                    b'x' * (self.executor.MAX_REPORT_BYTES + 1)):
            with self.subTest(raw_prefix=raw[:20]):
                with self.assertRaises(ValueError):
                    self.executor.review_report(raw)

    def test_cli_reports_fixed_errors_without_echoing_input(self):
        result = subprocess.run([sys.executable, str(ROOT / 'docs/examples/model_executor.py'), '-'],
                                input=b'{"secret": "\x1bBAD', capture_output=True, timeout=20)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, b'')
        self.assertEqual(json.loads(result.stderr), {'error': 'invalid_or_unsupported_report'})
        self.assertNotIn(b'BAD', result.stderr)


class DocumentedCommandExamplesTests(unittest.TestCase):
    def run_checked(self, argv, cwd, env, expected=0):
        argv = [str(value) for value in argv]
        result = subprocess.run(argv, cwd=cwd, env=env, text=True, encoding='utf-8',
                                capture_output=True, timeout=600)
        # Reproducible child-command receipts without dumping entire build manifests
        # or huge provenance objects. On failure retain the relevant diagnostics.
        print('documentation-command ' + json.dumps({
            'argv': argv, 'cwd': str(cwd), 'exit_status': result.returncode,
            'stdout_sha256': hashlib.sha256(result.stdout.encode()).hexdigest(),
            'stderr_sha256': hashlib.sha256(result.stderr.encode()).hexdigest()}, ensure_ascii=True), flush=True)
        self.assertEqual(result.returncode, expected, result.stdout[-12000:] + result.stderr[-12000:])
        return result

    def environment(self, base):
        home = base / 'isolated home'; home.mkdir(parents=True)
        return dict(PATH=os.defpath, HOME=str(home), XDG_CONFIG_HOME=str(home / 'config'),
                    XDG_STATE_HOME=str(home / 'state'), LANG='C.UTF-8', LC_ALL='C.UTF-8',
                    PIP_NO_INDEX='1', PIP_DISABLE_PIP_VERSION_CHECK='1',
                    PYTHONDONTWRITEBYTECODE='1', PYTHONNOUSERSITE='1',
                    GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull,
                    BUILD_PYTHON=sys.executable)

    def json_data(self, folder, name):
        document = json.loads((folder / name).read_bytes())
        self.assertTrue(document['ok'], document)
        self.assertEqual(document['exit_code'], 0)
        return document['data']

    def run_guide(self, name, command, source, folder, env):
        folder.mkdir(parents=True)
        body = '\n'.join(blocks(source / 'docs' / name, 'bash'))
        self.assertTrue(body)
        script = 'queuetie() { ' + shlex.quote(str(command)) + ' "$@"; }\n' + body
        return self.run_checked(['bash', '-euo', 'pipefail', '-c', script], folder, env)

    def assert_native_outputs(self, folder):
        raw = (folder / 'model-spec.txt').read_bytes().decode('utf-8')
        self.assertTrue(raw.startswith(' \t'))
        self.assertTrue(raw.endswith('\r\n'))
        listing = self.json_data(folder, 'providers.json')
        bundled = [row['candidate'] for row in listing['candidates']
                   if row['candidate']['source'] == 'bundled']
        self.assertEqual({row['provider_id'] for row in bundled}, set(PROVIDERS))
        self.assertTrue(listing['metadata_only'])
        for provider in PROVIDERS:
            data = self.json_data(folder, provider + '.json')
            resolved = data['model_resolution']
            self.assertEqual(resolved['status'], 'valid')
            self.assertEqual(resolved['validation_scope'], 'local')
            self.assertEqual(resolved['description_schema'], f'queuetie.{provider}.model.v1')
            self.assertEqual(resolved['provenance']['source'], 'bundled')
            self.assertEqual(resolved['description']['raw_spec'], data['model_override']['spec'])
            # Feed real CLI outcomes, not just consumer fixtures, for all five schemas.
            addressed = fixture_report(provider)
            addressed['data'].update(data)
            self.assertEqual(load_executor().review_report(json.dumps(addressed).encode())['decision'],
                             'review_required')
        raw_task = self.json_data(folder, 'raw-task.json')
        self.assertNotIn('model_resolution', raw_task)
        self.assertEqual(raw_task['model_override'], {'provider': 'codex', 'spec': raw})
        for name in ('resolved-task.json', 'completed.json', 'restored.json'):
            self.assertEqual(self.json_data(folder, name)['model_override'], raw_task['model_override'])
        self.assertEqual(self.json_data(folder, 'bare.json')['model_resolution']['description']['form'], 'bare')
        self.assertEqual(self.json_data(folder, 'invalid-inspection.json')['model_resolution']['status'], 'invalid')
        for name in ('rejected', 'required', 'check-failed', 'unit-failed'):
            error = json.loads((folder / (name + '.json')).read_bytes())
            self.assertFalse(error['ok'])
            self.assertEqual(error['exit_code'], 2)
            self.assertEqual(error['error']['code'], 'model_validation_failed')
        for name in ('rejected-stdout.txt', 'required-stdout.txt', 'check-stdout.txt', 'unit-stdout.txt'):
            self.assertEqual((folder / name).read_bytes(), b'')
        for name, policy, status in (('auto.json', 'auto', 'unvalidated'),
                                    ('skip.json', 'skip', 'unchecked')):
            validation = self.json_data(folder, name)['model_validation']
            self.assertEqual(validation['policy'], policy)
            self.assertTrue(validation['accepted'])
            self.assertEqual(validation['results'][0]['model_resolution']['status'], status)
        self.assertNotIn('01.04', (folder / 'TASKS.md').read_text())
        for name in ('check-warning.json', 'check-passed.json', 'archived.json'):
            self.json_data(folder, name)
        delegated = self.json_data(folder, 'delegated.json')
        self.assertIsNone(delegated['model_override'])
        self.assertEqual(delegated['model_resolution']['status'], 'not_applicable')
        executor = json.loads((folder / 'executor.json').read_bytes())
        self.assertEqual(executor['decision'], 'review_required')
        self.assertFalse(executor['execution_authorized'])
        self.assertEqual(executor['model_override']['spec'], raw)
        print('documentation-native: five schemas; exact CRLF; auto/required/skip; strict failures; '
              'unit agreement; delegation; completion/archive/restore; reviewed not executed', flush=True)

    def assert_author_outputs(self, folder):
        for stem in ('tokens', 'json'):
            review = self.json_data(folder, stem + '-review.json')
            self.assertFalse(review['code_executed'])
            provider = 'demo_tokens' if stem == 'tokens' else 'demo_json'
            interface = self.json_data(folder, provider + '-interface.json')
            self.assertTrue(interface['passed'])
            self.assertEqual(interface['check_scope'], 'interface_only')
            self.assertIsNone(interface['conformance'])
            self.assertFalse(interface['inspection']['parser_called'])
            report = self.json_data(folder, stem + '-conformance.json')
            self.assertTrue(report['passed'])
            self.assertTrue(report['conformance']['complete'])
            self.assertGreater(report['conformance']['expected_cases'], 5)
            self.assertEqual(report['conformance']['executed_attempts'],
                             report['conformance']['expected_cases'] * 2)
            description = self.json_data(folder, stem + '-description.json')
            self.assertEqual(description['model_resolution']['status'], 'valid')
        self.json_data(folder, 'revoked.json')
        self.assertEqual((folder / 'untrusted-stdout.txt').read_bytes(), b'')
        revoked = json.loads((folder / 'untrusted.json').read_bytes())
        self.assertEqual(revoked['exit_code'], 2)
        self.assertEqual(revoked['error']['details']['reason'], 'provider_untrusted')
        print('documentation-author: file and entry-point review/approval; interface parser exclusion; '
              'both complete repeated corpora; revoke prevents loading', flush=True)

    def run_documented_set(self, command, source, base, env, *, bundled_root):
        env = dict(env, EXAMPLES=str(source / 'docs/examples'))
        native = base / 'native examples ü'
        self.run_guide('NATIVE-MODELS.md', command, source, native, env)
        self.assert_native_outputs(native)
        native_roots = {row['candidate']['root']
                        for row in self.json_data(native, 'providers.json')['candidates']
                        if row['candidate']['source'] == 'bundled'}
        self.assertEqual(native_roots, {str(Path(bundled_root).resolve())})  # discovery roots are canonical
        # Deliberate authorization only for the shipped teaching fixtures: callers
        # must review arbitrary external code themselves. Nothing grants project trust.
        author = base / 'author examples ü'
        self.run_guide('PROVIDER-AUTHORING.md', command, source, author,
                       dict(env, QUEUETIE_APPROVE_REVIEWED_EXAMPLES='1'))
        self.assert_author_outputs(author)
        configured = base / 'explicit root ü'; configured.mkdir()
        text, = blocks(source / 'docs/CONFIG.md', 'toml')
        (configured / 'queuetie.toml').write_text(text, encoding='utf-8')
        unrelated = base / 'unrelated cwd'; unrelated.mkdir()
        listing = self.run_checked([command, 'providers', '--root', configured, 'list', '--json'],
                                   unrelated, env)
        listed = json.loads(listing.stdout)['data']
        self.assertEqual({row['candidate']['provider_id'] for row in listed['candidates']
                          if row['candidate']['source'] == 'bundled'}, set(PROVIDERS))
        self.assertEqual({row['candidate']['root'] for row in listed['candidates']
                          if row['candidate']['source'] == 'bundled'}, native_roots)
        for provider in PROVIDERS:
            request = self.json_data(native, provider + '.json')['model_override']
            result = self.run_checked([command, 'model', 'describe', '--root', configured,
                                      '--provider', provider, '--spec', request['spec'], '--strict', '--json'],
                                     unrelated, env)
            self.assertEqual(json.loads(result.stdout)['data']['model_resolution']['status'], 'valid')

    def test_verbatim_source_and_sdist_installed_examples(self):
        sys.path.insert(0, str(ROOT / 'scripts'))
        try:
            from release_support import copy_sources, manifest
        finally:
            sys.path.pop(0)
        original = manifest(ROOT)
        with tempfile.TemporaryDirectory(prefix='queuetie documented ü ') as directory:
            base = Path(directory)
            source = base / 'source tree'
            inputs = copy_sources(ROOT, source)
            source_env = self.environment(base / 'source context')
            source_venv = base / 'source interpreter'
            source_env.update(QUEUETIE_PYTHON=sys.executable, QUEUETIE_VENV=str(source_venv),
                              PROVIDER_PYTHON=str(source_venv / 'bin/python'))
            self.run_checked([source / 'queuetie', '--version'], base, source_env)
            self.run_documented_set(source / 'queuetie', source, base / 'source checks', source_env,
                                    bundled_root=source / 'src/queuetie/provider_plugins')

            output = base / 'distributions'; output.mkdir()
            build_env = self.environment(base / 'build context')
            self.run_checked([sys.executable, '-c',
                              'from setuptools.build_meta import build_sdist; import sys; build_sdist(sys.argv[1])',
                              output], source, build_env)
            sdist, = output.glob('*.tar.gz')
            unpacked = base / 'delivered source'; unpacked.mkdir()
            with tarfile.open(sdist) as archive:
                roots = {Path(member.name).parts[0] for member in archive.getmembers()}
                self.assertEqual(len(roots), 1)
                prefix, = roots
                for relative, entry in inputs.items():
                    member = archive.getmember(prefix + '/' + relative)
                    self.assertEqual(hashlib.sha256(archive.extractfile(member).read()).hexdigest(),
                                     entry['sha256'], relative)
                    self.assertEqual(member.mode & 0o777, entry['mode'], relative)
                for member in archive.getmembers():
                    relative = Path(member.name)
                    self.assertFalse(relative.is_absolute())
                    self.assertNotIn('..', relative.parts)
                    self.assertTrue(member.isdir() or member.isfile())
                    target = unpacked / relative
                    if member.isdir():
                        target.mkdir(parents=True, exist_ok=True)
                    else:
                        target.parent.mkdir(parents=True, exist_ok=True)
                        target.write_bytes(archive.extractfile(member).read())
                        target.chmod(member.mode & 0o777)
            delivered = unpacked / prefix
            self.run_checked([sys.executable, '-c',
                              'from setuptools.build_meta import build_wheel; import sys; build_wheel(sys.argv[1])',
                              output], delivered, build_env)
            wheel, = output.glob('*.whl')
            with zipfile.ZipFile(wheel) as archive:
                for provider in PROVIDERS:
                    for suffix in (f'{provider}.py', f'{provider}.provider.json',
                                   f'{provider}_data/description-schema.json',
                                   f'{provider}_data/capabilities.json', f'{provider}_data/sources.json'):
                        name = 'queuetie/provider_plugins/' + suffix
                        self.assertEqual(archive.read(name), (source / 'src' / name).read_bytes())
            installed = base / 'installed interpreter'
            installed_env = self.environment(base / 'installed context')
            self.run_checked([sys.executable, '-m', 'venv', installed], base, installed_env)
            python = installed / 'bin/python'
            command = installed / 'bin/queuetie'
            installed_env['PROVIDER_PYTHON'] = str(python)
            self.run_checked([python, '-m', 'pip', 'install', '--no-index', '--no-deps', wheel],
                             base, installed_env)
            location = self.run_checked([python, '-c', 'import queuetie; print(queuetie.__file__)'],
                                        base, installed_env).stdout.strip()
            self.assertTrue(Path(location).resolve().is_relative_to(Path(installed).resolve()))
            self.assertFalse(Path(location).resolve().is_relative_to(Path(source).resolve()))
            self.run_documented_set(command, delivered, base / 'installed checks', installed_env,
                                    bundled_root=Path(location).parent / 'provider_plugins')
            for name in ('newcomer', 'maintainer'):
                project = base / ('installed ' + name); project.mkdir()
                self.run_checked(['bash', delivered / 'docs/examples' / (name + '.sh')], project,
                                 dict(installed_env, QUEUETIE=str(command)))
            print(f'documentation-install: {len(inputs)} source/sdist leaves verified; '
                  f'wheel={wheel.name}; isolated module={location}', flush=True)
        self.assertEqual(manifest(ROOT), original, 'Documentation checks must not mutate source')
