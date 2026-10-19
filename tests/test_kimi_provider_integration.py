"""20.02 bundled Kimi discovery, captured workers and public conformance tests.

The six independent conformance tests allow the full corpus to be run in
separate bounded invocations. Literal expectations remain the 20.01 corpus;
23 inputs rejected by native/configuration transport are covered by direct
provider tests instead of inventing worker invocations for them.
"""
from collections import Counter
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from kimi_provider_support import (
    ROOT, FIXTURES, CASES, MESSAGES, SUITES, spec, WORKER_GUARD, GUARD_RECEIPT,
)
from queuetie.provider_artifacts import ArtifactError, recheck_artifact
from queuetie.provider_configuration import resolve_provider_configuration
from queuetie.provider_conformance import check_provider, read_suite
from queuetie.provider_discovery import bundled_provider_directory
from queuetie.provider_limits import CancellationToken
from queuetie.provider_resolution import ProviderResolver
from queuetie.provider_trust import UserTrustStore, AuthorizedArtifact
from queuetie import provider_worker
from path_fixtures import installation_directory
from model_cli_workflow_support import harness_timeout


class KimiProviderIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='qt kimi provider ')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.root.chmod(0o700)
        self.store = UserTrustStore(self.root / 'trust')

    def resolver(self, **settings):
        layer = {'discovery': {'include_user': False, 'include_entry_points': False}}
        layer.update(settings)
        configuration = resolve_provider_configuration(invocation=layer)
        return ProviderResolver(configuration, self.store)

    def resolve(self, raw='kimi-k3', config=None, resolver=None):
        service = resolver or self.resolver(settings={'kimi': {} if config is None else config})
        return service.resolve({'provider': 'kimi', 'spec': raw})

    def auth(self):
        return self.resolver().prepare_provider('kimi')[1]

    def copied_package(self):
        package = installation_directory(self.root / 'installation')
        package.mkdir()
        shutil.copytree(bundled_provider_directory(), package / 'provider_plugins')
        return package

    def cli(self, *args, expected=0):
        home = self.root / 'home'
        home.mkdir(exist_ok=True, mode=0o700)
        # All child inputs are explicit and credential-free, even when this
        # test is invoked outside the managed evidence runner.
        environment = {
            'PATH': os.defpath, 'LANG': 'C.UTF-8',
            'PYTHONPATH': str(ROOT / 'src'), 'HOME': str(home),
            'XDG_CONFIG_HOME': str(home / 'config'),
            'XDG_STATE_HOME': str(home / 'state'),
            'PYTHONDONTWRITEBYTECODE': '1', 'PIP_NO_INDEX': '1',
        }
        result = subprocess.run(
            [sys.executable, '-B', '-S', '-m', 'queuetie', *map(str, args), '--json'],
            cwd=self.root, env=environment, capture_output=True, text=True,
            timeout=harness_timeout(args, default=115),
        )
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        self.assertEqual(result.stderr if expected == 0 else result.stdout, '')
        return json.loads(result.stdout if expected == 0 else result.stderr)

    def test_public_suites_preserve_all_worker_eligible_literal_expectations(self):
        index = json.loads((FIXTURES / 'conformance-index.json').read_text(encoding='utf-8'))
        by_fixture = {case['id']: case for case in CASES}
        mapped = {row['case_id']: row for row in index['mapped']}
        self.assertEqual(len(CASES), 378)
        self.assertEqual(len(mapped), len(index['mapped']))
        self.assertEqual([path.name for path in SUITES],
                         ['conformance-1.json', 'conformance-2.json',
                          'conformance-3.json', 'conformance-4.json',
                          'conformance-5.json', 'conformance-6.json'])
        ids = []
        for suite_index, path in enumerate(SUITES):
            suite = read_suite(path).to_dict()
            self.assertEqual(suite['provider'], 'kimi')
            self.assertEqual(suite['identity'], {
                'api_version': 1, 'provider_id': 'kimi', 'plugin_version': '1.0.0',
                'description_schema': 'queuetie.kimi.model.v1',
            })
            self.assertEqual(len(suite['cases']), (60, 59, 59, 59, 59, 59)[suite_index])
            for row in suite['cases']:
                ids.append(row['id'])
                mapping = mapped[row['id']]
                source = by_fixture[mapping['fixture_id']]
                self.assertEqual(mapping['suite'], path.name)
                self.assertEqual(row['spec'], source['raw_spec'])
                self.assertEqual(row['config'], source['config'])
                expected = source['expected']
                if source['accepted']:
                    diagnostics = [
                        {'code': code, 'message': MESSAGES[code], 'severity': 'warning'}
                        for code in expected['diagnostic_codes']
                    ]
                    literal = {
                        'status': 'valid', 'reason': None,
                        'description': expected['description'], 'diagnostics': diagnostics,
                    }
                else:
                    model_error = expected['error_kind'] == 'model_spec'
                    reason = 'invalid_model_spec' if model_error else 'invalid_provider_config'
                    code = expected['code']
                    literal = {
                        'status': 'invalid' if model_error else 'plugin_error',
                        'reason': reason, 'description': None,
                        'diagnostics': [
                            {'code': reason, 'message': MESSAGES[code], 'severity': 'error'},
                            {'code': code, 'message': MESSAGES[code], 'severity': 'error'},
                        ],
                    }
                self.assertEqual(row['expect'], literal, source['id'])
        self.assertEqual(Counter(ids), Counter(mapped.keys()))
        eligible = {case['id'] for case in CASES
                    if case['native_input_valid'] and type(case['config']) is dict}
        self.assertEqual(len(eligible), 355)
        self.assertEqual(Counter(row['fixture_id'] for row in index['mapped']), Counter(eligible))
        direct = {row['id'] for row in index['direct_only']}
        self.assertEqual(len(direct), 23)
        self.assertEqual(len(direct), len(index['direct_only']))
        self.assertEqual(eligible | direct, set(by_fixture))
        self.assertFalse(eligible & direct)
        self.assertTrue(all(row['reason'] and row['coverage'] for row in index['direct_only']))
        # Every declared diagnostic is exercised by the complete direct corpus.
        codes = {case['expected']['code'] for case in CASES if not case['accepted']}
        codes.update(code for case in CASES if case['accepted']
                     for code in case['expected']['diagnostic_codes'])
        self.assertEqual(set(MESSAGES), codes)

    def test_bundled_discovery_is_metadata_only_and_has_no_helper_candidates(self):
        configuration = self.resolver().configuration
        with patch('builtins.__import__', wraps=__import__) as imports, \
             patch('queuetie.provider_artifacts.read_relative', side_effect=AssertionError('source read')), \
             patch.object(provider_worker.subprocess, 'Popen', side_effect=AssertionError('worker launched')):
            discovered = configuration.discover()
        candidates = [candidate for candidate in discovered.candidates if candidate.provider_id == 'kimi']
        self.assertEqual(len(candidates), 1)
        self.assertEqual(candidates[0].source, 'bundled')
        self.assertEqual(Path(candidates[0].path), bundled_provider_directory() / 'kimi.py')
        self.assertFalse(any(candidate.provider_id.startswith('kimi_')
                             for candidate in discovered.candidates))
        self.assertFalse(any('provider_plugins' in str(call.args[0]) or call.args[0] == 'kimi'
                             for call in imports.call_args_list))
        self.assertFalse(self.store.directory.exists())

    def test_capture_includes_declaration_and_all_revisioned_data(self):
        authorization = self.auth()
        artifact = authorization.artifact
        self.assertEqual(artifact.identity['source'], 'bundled')
        self.assertEqual({item.path for item in artifact.files}, {
            'kimi.py', 'kimi.provider.json', 'kimi_data/capabilities.json',
            'kimi_data/description-schema.json', 'kimi_data/sources.json',
        })
        for item in artifact.files:
            self.assertEqual(item.content, (bundled_provider_directory() / item.path).read_bytes())
        self.assertEqual(authorization.decision.scope, 'bundled_installation')
        self.assertEqual(recheck_artifact(artifact).fingerprint, artifact.fingerprint)
        self.assertFalse(self.store.directory.exists())

    def test_real_bundled_worker_preserves_raw_provenance_silence_and_cleanup(self):
        raw = ' \r\n' + spec(surface='responses', reasoning_effort='high') + '\t'
        result = self.resolve(raw)
        self.assertEqual(result.resolution.status, 'valid', result.to_dict())
        self.assertEqual(result.resolution.description['raw_spec'], raw)
        self.assertEqual(result.resolution.model_override, {'provider': 'kimi', 'spec': raw})
        self.assertEqual(result.resolution.description['requested'], {
            'model': 'kimi-k3', 'surface': 'responses',
            'reasoning_effort': 'high',
        })
        self.assertEqual([diagnostic.code for diagnostic in result.resolution.diagnostics],
                         ['kimi.unverified_capabilities'])
        self.assertEqual(result.provenance['source'], 'bundled')
        self.assertEqual(result.provenance['authorization']['scope'], 'bundled_installation')
        worker = result.provenance['worker']
        self.assertIs(type(worker['pid']), int)
        self.assertNotEqual(worker['pid'], os.getpid())
        self.assertEqual(worker['returncode'], 0)
        self.assertEqual(worker['phase'], 'parse')
        self.assertTrue(worker['cleanup']['leader_reaped'])
        self.assertEqual(worker['cleanup']['errors'], [])
        self.assertEqual((result.stdout, result.stderr), (b'', b''))
        self.assertFalse(self.store.directory.exists())

    def test_loaded_interface_uses_real_worker_without_model_request(self):
        result = self.auth().inspect()
        self.assertEqual(result.inspection.status, 'loaded')
        self.assertEqual(result.inspection.plugin.api_version, 1)
        self.assertEqual(result.inspection.plugin.provider_id, 'kimi')
        self.assertEqual(result.inspection.plugin.plugin_version, '1.0.0')
        self.assertEqual(result.inspection.plugin.description_schema, 'queuetie.kimi.model.v1')
        self.assertEqual(result.phase, 'inspect')
        self.assertIs(type(result.pid), int)
        self.assertNotEqual(result.pid, os.getpid())
        self.assertEqual((result.stdout, result.stderr), (b'', b''))

    def _check_conformance_suite(self, number):
        path = SUITES[number - 1]
        report = check_provider(self.auth(), read_suite(path), repeats=2, timeout_seconds=300).to_dict()
        self.assertTrue(report['passed'], report)
        self.assertTrue(report['complete'])
        self.assertIsNone(report['stopped_reason'])
        self.assertEqual(report['expected_cases'], (60, 59, 59, 59, 59, 59)[number - 1])
        self.assertEqual(report['executed_attempts'], 2 * report['expected_cases'])
        index = json.loads((FIXTURES / 'conformance-index.json').read_text(encoding='utf-8'))
        expected_ids = [row['case_id'] for row in index['mapped'] if row['suite'] == path.name]
        self.assertEqual(Counter(case['id'] for case in report['cases']), Counter(expected_ids))
        pids = []
        for case in report['cases']:
            self.assertTrue(case['passed'])
            self.assertEqual(case['issues'], [])
            self.assertEqual(len(case['runs']), 2)
            self.assertEqual(len({run['result_sha256'] for run in case['runs']}), 1)
            for run in case['runs']:
                pids.append(run['worker_pid'])
                self.assertEqual((run['stdout_bytes'], run['stderr_bytes']), (0, 0))
                self.assertEqual(run['worker_returncode'], 0)
        self.assertEqual(len(pids), 2 * report['expected_cases'])
        self.assertTrue(all(type(pid) is int and pid != os.getpid() for pid in pids))
        self.assertEqual(len(set(pids)), len(pids))
        self.assertFalse(self.store.directory.exists())

    def test_conformance_suite_1(self):
        self._check_conformance_suite(1)

    def test_conformance_suite_2(self):
        self._check_conformance_suite(2)

    def test_conformance_suite_3(self):
        self._check_conformance_suite(3)

    def test_conformance_suite_4(self):
        self._check_conformance_suite(4)

    def test_conformance_suite_5(self):
        self._check_conformance_suite(5)

    def test_conformance_suite_6(self):
        self._check_conformance_suite(6)

    def test_invalid_spec_and_configuration_have_distinct_worker_outcomes(self):
        for raw, config, status, reason, code in (
            (spec('kimi-k2.6', surface='chat-completions', reasoning_effort='max'), {},
             'invalid', 'invalid_model_spec', 'kimi.unsupported_effort'),
            (spec('kimi-k2.6', surface='responses'), {},
             'invalid', 'invalid_model_spec', 'kimi.unsupported_surface'),
            ('bad!', {'unknown_model_policy': 'no'},
             'plugin_error', 'invalid_provider_config', 'kimi.config_value'),
            ('kimi-future-2099', {'unknown_model_policy': 'reject'},
             'invalid', 'invalid_model_spec', 'kimi.unknown_model'),
        ):
            with self.subTest(raw=raw, config=config):
                result = self.resolve(raw, config)
                self.assertEqual((result.resolution.status, result.resolution.reason), (status, reason))
                self.assertEqual(result.resolution.model_override, {'provider': 'kimi', 'spec': raw})
                self.assertIsNone(result.resolution.description)
                self.assertEqual([diagnostic.code for diagnostic in result.resolution.diagnostics],
                                 [reason, code])
                self.assertEqual(result.provenance['worker']['returncode'], 0)
                self.assertEqual((result.stdout, result.stderr), (b'', b''))

    def test_worker_ignores_poisoned_environment_and_local_client_files(self):
        # Deliberately synthetic probes; these are not claims about a vendor's
        # configuration lookup paths or real credentials.
        home = self.root / 'poison'
        (home / '.kimi').mkdir(parents=True)
        (home / '.config' / 'kimi').mkdir(parents=True)
        (home / '.kimi/config.toml').write_text('default_model = "do-not-use"\n', encoding='utf-8')
        (home / '.kimi/settings.json').write_text('{"model":"do-not-use"}\nINVALID\n', encoding='utf-8')
        (home / '.kimi/credentials.json').write_text('SYNTHETIC-NOT-A-CREDENTIAL', encoding='utf-8')
        (home / '.config/kimi/config.json').write_text('{"reasoning_effort":"none"}', encoding='utf-8')
        (self.root / '.kimi').mkdir()
        (self.root / '.kimi/settings.json').write_text('do-not-use', encoding='utf-8')
        environment = {
            'HOME': str(home), 'KIMI_CONFIG_DIR': str(home / '.kimi'),
            'MOONSHOT_MODEL': 'do-not-use', 'KIMI_MODEL': 'do-not-use',
            'KIMI_REASONING_EFFORT': 'none', 'MOONSHOT_API_KEY': 'SYNTHETIC-NOT-A-CREDENTIAL',
            'KIMI_API_KEY': 'SYNTHETIC-NOT-A-CREDENTIAL', 'KIMI_MODEL_NAME': 'do-not-use',
        }
        service = self.resolver()
        raw = spec(surface='responses', reasoning_effort='high')
        baseline = self.resolve(raw, resolver=service)
        with patch.dict(os.environ, environment), \
             patch.object(provider_worker.subprocess, 'Popen', wraps=subprocess.Popen) as launches:
            result = self.resolve(raw, resolver=service)
        self.assertEqual(result.resolution.status, 'valid', result.to_dict())
        self.assertEqual(result.resolution.to_dict(), baseline.resolution.to_dict())
        actual = launches.call_args.kwargs['env']
        self.assertEqual(set(actual), {'HOME', 'TMPDIR', 'PATH', 'LANG'})
        self.assertNotEqual(actual['HOME'], str(home))
        self.assertNotIn('SYNTHETIC', json.dumps(result.to_dict()))
        self.assertNotIn('do-not-use', json.dumps(result.to_dict()))

    def test_import_and_parse_under_positive_controlled_offline_worker_guards(self):
        command = provider_worker._worker_command

        def guarded(*args):
            argv = command(*args)
            index = argv.index('-c') + 1
            marker = 'from queuetie.provider_worker_process import main\n'
            self.assertIn(marker, argv[index])
            argv[index] = argv[index].replace(marker, marker + WORKER_GUARD + '\n')
            return argv

        with patch.object(provider_worker, '_worker_command', side_effect=guarded):
            for raw, config, status in (
                (spec(surface='responses', reasoning_effort='high'), {}, 'valid'),
                (spec('kimi-k2.6', surface='chat-completions', thinking={'type':'enabled', 'keep':None}), {}, 'valid'),
                (spec('kimi-future-2099', surface='responses', reasoning_effort='low'), {}, 'valid'),
                (spec(surface='chat-completions', reasoning_effort='high'), {}, 'valid'),
                (spec('kimi-k2.7-code', surface='chat-completions', thinking={'keep':'all'}), {}, 'valid'),
                (spec('kimi-k2.6', surface='chat-completions', thinking={'type':'disabled', 'keep':'all'}), {}, 'valid'),
                (spec('kimi-for-coding', surface='code-messages', reasoning_effort='max'), {}, 'valid'),
                (spec('kimi-k2.6', surface='messages', reasoning_effort='low'), {}, 'valid'),
                ('bad!', {}, 'invalid'),
                ('kimi-k3', {'unknown_model_policy': 'bad'}, 'plugin_error'),
            ):
                with self.subTest(raw=raw, config=config):
                    result = self.resolve(raw, config)
                    self.assertEqual(result.resolution.status, status, result.to_dict())
                    self.assertEqual(result.stderr, GUARD_RECEIPT)
                    self.assertEqual(result.stdout, b'')
                    self.assertEqual(result.provenance['worker']['returncode'], 0)
                    self.assertTrue(result.provenance['worker']['cleanup']['leader_reaped'])
                    self.assertEqual(result.provenance['worker']['cleanup']['errors'], [])

    def test_damaged_packaged_table_is_plugin_failure_not_request_rejection(self):
        package = self.copied_package()
        (package / 'provider_plugins/kimi_data/capabilities.json').write_text('{}', encoding='utf-8')
        with patch('queuetie.provider_discovery._PACKAGE_DIRECTORY', package):
            result = self.resolve()
        self.assertEqual((result.resolution.status, result.resolution.reason), ('plugin_error', 'import_failed'))
        self.assertIsNone(result.resolution.description)

    def test_missing_packaged_table_is_rejected_before_worker_launch(self):
        package = self.copied_package()
        (package / 'provider_plugins/kimi_data/capabilities.json').unlink()
        with patch('queuetie.provider_discovery._PACKAGE_DIRECTORY', package), \
             patch.object(AuthorizedArtifact, 'execute', side_effect=AssertionError('executed')):
            result = self.resolve()
        self.assertEqual((result.resolution.status, result.resolution.reason),
                         ('plugin_error', 'provider_artifact_error'))
        self.assertIsNone(result.resolution.description)
        self.assertIsNone(result.provenance['worker'])

    def test_missing_declaration_entry_cannot_fall_back_to_live_package_data(self):
        package = self.copied_package()
        declaration = package / 'provider_plugins/kimi.provider.json'
        data = json.loads(declaration.read_text(encoding='utf-8'))
        data['files'].remove('kimi_data/capabilities.json')
        declaration.write_text(json.dumps(data), encoding='utf-8')
        self.assertTrue((package / 'provider_plugins/kimi_data/capabilities.json').exists())
        with patch('queuetie.provider_discovery._PACKAGE_DIRECTORY', package):
            result = self.resolve()
        self.assertEqual((result.resolution.status, result.resolution.reason), ('plugin_error', 'import_failed'))
        self.assertIsNone(result.resolution.description)

    def test_revisioned_data_change_invalidates_captured_artifact(self):
        package = self.copied_package()
        with patch('queuetie.provider_discovery._PACKAGE_DIRECTORY', package):
            artifact = self.auth().artifact
            path = package / 'provider_plugins/kimi_data/capabilities.json'
            path.write_bytes(path.read_bytes() + b'\n')
            with self.assertRaises(ArtifactError) as raised:
                recheck_artifact(artifact)
            self.assertEqual(raised.exception.code, 'artifact_changed')

    def test_symlinked_capability_data_is_rejected_before_worker_launch(self):
        package = self.copied_package()
        path = package / 'provider_plugins/kimi_data/capabilities.json'
        target = self.root / 'other.json'
        target.write_bytes(path.read_bytes())
        path.unlink()
        path.symlink_to(target)
        with patch('queuetie.provider_discovery._PACKAGE_DIRECTORY', package), \
             patch.object(AuthorizedArtifact, 'execute', side_effect=AssertionError('executed')):
            result = self.resolve()
        self.assertEqual(result.resolution.status, 'plugin_error')
        self.assertEqual(result.resolution.reason, 'provider_artifact_error')
        self.assertIsNone(result.provenance['worker'])

    def test_disabled_provider_and_unrequested_resolution_never_load_plugin(self):
        candidate = next(candidate for candidate in self.resolver().configuration.discover().candidates
                         if candidate.provider_id == 'kimi')
        resolver = self.resolver(disabled_candidates=[candidate.candidate_id])
        with patch.object(AuthorizedArtifact, 'execute', side_effect=AssertionError('executed')), \
             patch.object(provider_worker.subprocess, 'Popen', side_effect=AssertionError('launched')):
            result = self.resolve(resolver=resolver)
            self.assertEqual((result.resolution.status, result.resolution.reason),
                             ('unvalidated', 'provider_disabled'))
            for mode in ('skip', 'inspect'):
                result = self.resolver().resolve({'provider': 'kimi', 'spec': 'bad!'}, mode=mode)
                self.assertEqual(result.resolution.status, 'unchecked')
                self.assertIsNone(result.provenance)

    def test_cancel_before_worker_is_not_a_valid_description(self):
        token = CancellationToken()
        token.cancel()
        with patch.object(provider_worker.subprocess, 'Popen', side_effect=AssertionError('launched')):
            result = self.resolver().resolve({'provider': 'kimi', 'spec': 'kimi-k3'}, cancellation=token)
        self.assertEqual(result.resolution.reason, 'worker_cancelled')
        self.assertIsNone(result.resolution.description)

    def test_untrusted_project_lookalike_cannot_replace_bundled_kimi(self):
        external = self.root / 'external'
        external.mkdir()
        (external / 'kimi.py').write_text('raise RuntimeError("must not import")\n', encoding='utf-8')
        resolver = self.resolver(discovery={
            'directories': [str(external)], 'include_user': False, 'include_entry_points': False,
        })
        result = self.resolve(resolver=resolver)
        self.assertEqual(result.resolution.status, 'valid', result.to_dict())
        self.assertEqual(result.provenance['source'], 'bundled')
        self.assertFalse(result.provenance['selection']['explicit_external_replacement'])
        self.assertFalse(self.store.directory.exists())

    def test_public_standalone_valid_warning_and_strict_failure(self):
        result = self.cli('model', 'describe', '--provider', 'kimi', '--spec', 'kimi-k3')
        self.assertEqual(result['data']['model_resolution']['status'], 'valid')
        warning = self.cli('model', 'describe', '--provider', 'kimi',
                           '--spec', 'kimi-future-2099', '--strict')
        self.assertEqual(warning['data']['model_resolution']['diagnostics'][0]['code'], 'kimi.unknown_model')
        rejected = self.cli('model', 'describe', '--provider', 'kimi', '--spec',
                            spec('kimi-k2.6', surface='chat-completions', reasoning_effort='max'),
                            '--strict', expected=2)
        self.assertEqual(rejected['error']['code'], 'model_validation_failed')
        self.assertFalse((self.root / 'TASKS.md').exists())
        self.assertFalse(self.store.directory.exists())

    def test_public_providers_conformance_cli_with_real_bundled_provider(self):
        result = self.cli(
            'providers', '--no-project', '--no-user-config', '--no-user-directory',
            '--no-entry-points', '--trust-store', self.store.directory,
            'check', 'kimi', '--suite', SUITES[0], '--repeats', '2', '--timeout', '300',
        )
        self.assertTrue(result['data']['conformance']['passed'])
        self.assertTrue(result['data']['conformance']['complete'])
        self.assertEqual(result['data']['conformance']['executed_attempts'], 120)
        self.assertFalse(self.store.directory.exists())


if __name__ == '__main__':
    unittest.main()
