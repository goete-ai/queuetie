"""21.02 bundled DeepSeek discovery, real workers and public conformance.

The six bounded suites preserve all 369 transport-eligible expectations from
the independent 21.01 corpus. The other 27 cases belong to the direct public
plugin corpus because native/configuration transport rejects them first.
Source/wrapper/installed workflow qualification remains task 21.03.
"""
from collections import Counter
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from deepseek_provider_support import (
    FIXTURES, CASES, MESSAGES, SUITES, spec, WORKER_GUARD, GUARD_RECEIPT,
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


SUITE_CASE_COUNTS = (62, 62, 62, 61, 61, 61)


class DeepSeekProviderIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='qt deepseek provider ')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.root.chmod(0o700)
        self.store = UserTrustStore(self.root / 'trust')

    def resolver(self, **settings):
        layer = {'discovery': {'include_user': False, 'include_entry_points': False}}
        layer.update(settings)
        configuration = resolve_provider_configuration(invocation=layer)
        return ProviderResolver(configuration, self.store)

    def resolve(self, raw='deepseek-flash', config=None, resolver=None):
        service = resolver or self.resolver(settings={'deepseek': {} if config is None else config})
        return service.resolve({'provider': 'deepseek', 'spec': raw})

    def auth(self):
        return self.resolver().prepare_provider('deepseek')[1]

    def copied_package(self):
        package = installation_directory(self.root / 'installation')
        package.mkdir()
        shutil.copytree(bundled_provider_directory(), package / 'provider_plugins')
        return package

    def test_public_suites_preserve_every_worker_eligible_literal_expectation(self):
        index = json.loads((FIXTURES / 'conformance-index.json').read_text(encoding='utf-8'))
        by_fixture = {case['id']: case for case in CASES}
        mapped = {row['case_id']: row for row in index['mapped']}
        self.assertEqual(len(CASES), 396)
        self.assertEqual(len(mapped), len(index['mapped']))
        self.assertEqual([path.name for path in SUITES],
                         ['conformance-1.json', 'conformance-2.json',
                          'conformance-3.json', 'conformance-4.json',
                          'conformance-5.json', 'conformance-6.json'])
        ids = []
        for suite_index, path in enumerate(SUITES):
            suite = read_suite(path).to_dict()
            self.assertEqual(suite['provider'], 'deepseek')
            self.assertEqual(suite['identity'], {
                'api_version': 1, 'provider_id': 'deepseek', 'plugin_version': '1.0.0',
                'description_schema': 'queuetie.deepseek.model.v1',
            })
            self.assertEqual(len(suite['cases']), SUITE_CASE_COUNTS[suite_index])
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
        self.assertEqual(len(eligible), 369)
        self.assertEqual(Counter(row['fixture_id'] for row in index['mapped']), Counter(eligible))
        direct = {row['id'] for row in index['direct_only']}
        self.assertEqual(len(direct), 27)
        self.assertEqual(len(direct), len(index['direct_only']))
        self.assertEqual(eligible | direct, set(by_fixture))
        self.assertFalse(eligible & direct)
        self.assertTrue(all(row['reason'] and row['coverage'] for row in index['direct_only']))
        # Every pinned diagnostic is exercised by the full direct corpus.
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
        candidates = [candidate for candidate in discovered.candidates if candidate.provider_id == 'deepseek']
        self.assertEqual(len(candidates), 1)
        self.assertEqual(candidates[0].source, 'bundled')
        self.assertEqual(Path(candidates[0].path), bundled_provider_directory() / 'deepseek.py')
        self.assertFalse(any(candidate.provider_id.startswith('deepseek_')
                             for candidate in discovered.candidates))
        self.assertFalse(any('provider_plugins' in str(call.args[0]) or call.args[0] == 'deepseek'
                             for call in imports.call_args_list))
        self.assertFalse(self.store.directory.exists())

    def test_capture_includes_declaration_and_all_revisioned_data(self):
        authorization = self.auth()
        artifact = authorization.artifact
        self.assertEqual(artifact.identity['source'], 'bundled')
        self.assertEqual({item.path for item in artifact.files}, {
            'deepseek.py', 'deepseek.provider.json', 'deepseek_data/capabilities.json',
            'deepseek_data/description-schema.json', 'deepseek_data/sources.json',
        })
        for item in artifact.files:
            self.assertEqual(item.content, (bundled_provider_directory() / item.path).read_bytes())
        self.assertEqual(authorization.decision.scope, 'bundled_installation')
        self.assertEqual(recheck_artifact(artifact).fingerprint, artifact.fingerprint)
        self.assertFalse(self.store.directory.exists())

    def test_real_bundled_worker_preserves_raw_provenance_silence_and_cleanup(self):
        raw = ' \r\n' + spec('deepseek-v4-flash', thinking={'type': 'enabled'}, reasoning_effort='medium') + '\t'
        result = self.resolve(raw)
        self.assertEqual(result.resolution.status, 'valid', result.to_dict())
        self.assertEqual(result.resolution.description['raw_spec'], raw)
        self.assertEqual(result.resolution.model_override, {'provider': 'deepseek', 'spec': raw})
        self.assertEqual(result.resolution.description['requested'], {
            'model': 'deepseek-v4-flash', 'thinking': {'type': 'enabled'},
            'reasoning_effort': 'medium',
        })
        self.assertEqual([diagnostic.code for diagnostic in result.resolution.diagnostics],
                         ['deepseek.model_alias', 'deepseek.effort_alias'])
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
        self.assertEqual(result.inspection.plugin.provider_id, 'deepseek')
        self.assertEqual(result.inspection.plugin.plugin_version, '1.0.0')
        self.assertEqual(result.inspection.plugin.description_schema, 'queuetie.deepseek.model.v1')
        self.assertEqual(result.phase, 'inspect')
        self.assertIs(type(result.pid), int)
        self.assertNotEqual(result.pid, os.getpid())
        self.assertEqual((result.stdout, result.stderr), (b'', b''))

    def _check_conformance_suite(self, number):
        path = SUITES[number - 1]
        report = check_provider(self.auth(), read_suite(path), repeats=2, timeout_seconds=110).to_dict()
        self.assertTrue(report['passed'], report)
        self.assertTrue(report['complete'])
        self.assertIsNone(report['stopped_reason'])
        self.assertEqual(report['expected_cases'], SUITE_CASE_COUNTS[number - 1])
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
            (spec(thinking={'type': 'enabled'}, reasoning_effort='none'), {},
             'invalid', 'invalid_model_spec', 'deepseek.conflicting_controls'),
            (spec(reasoning_content='synthetic-message-data'), {},
             'invalid', 'invalid_model_spec', 'deepseek.unsupported_option'),
            (spec(reasoning_efort='high'), {},
             'invalid', 'invalid_model_spec', 'deepseek.unknown_option'),
            ('bad!', {'unknown_model_policy': 'no'},
             'plugin_error', 'invalid_provider_config', 'deepseek.config_value'),
            ('deepseek-future-2099', {'unknown_model_policy': 'reject'},
             'invalid', 'invalid_model_spec', 'deepseek.unknown_model'),
            ('deepseek-chat', {'unknown_model_policy': 'reject'},
             'invalid', 'invalid_model_spec', 'deepseek.unknown_model'),
        ):
            with self.subTest(raw=raw, config=config):
                result = self.resolve(raw, config)
                self.assertEqual((result.resolution.status, result.resolution.reason), (status, reason))
                self.assertEqual(result.resolution.model_override, {'provider': 'deepseek', 'spec': raw})
                self.assertIsNone(result.resolution.description)
                self.assertEqual([diagnostic.code for diagnostic in result.resolution.diagnostics],
                                 [reason, code])
                self.assertEqual(result.provenance['worker']['returncode'], 0)
                self.assertEqual((result.stdout, result.stderr), (b'', b''))

    def test_worker_ignores_poisoned_environment_and_local_client_files(self):
        # Synthetic probes, not assertions about a vendor's actual configuration
        # layout. No real account, key or installed client is used by this test.
        home = self.root / 'poison'
        (home / '.deepseek').mkdir(parents=True)
        (home / '.config' / 'deepseek').mkdir(parents=True)
        (home / '.deepseek/config.toml').write_text('default_model = "do-not-use"\n', encoding='utf-8')
        (home / '.deepseek/settings.json').write_text('{"model":"do-not-use"}\nINVALID\n', encoding='utf-8')
        (home / '.deepseek/credentials.json').write_text('SYNTHETIC-NOT-A-CREDENTIAL', encoding='utf-8')
        (home / '.config/deepseek/config.json').write_text('{"reasoning_effort":"none"}', encoding='utf-8')
        environment = {
            'HOME': str(home), 'DEEPSEEK_CONFIG_DIR': str(home / '.deepseek'),
            'XDG_CONFIG_HOME': str(home / '.config'),
            'DEEPSEEK_MODEL': 'do-not-use', 'DEEPSEEK_MODEL_NAME': 'do-not-use',
            'DEEPSEEK_REASONING_EFFORT': 'none', 'DEEPSEEK_THINKING': 'disabled',
            'DEEPSEEK_API_KEY': 'SYNTHETIC-NOT-A-CREDENTIAL',
            'OPENAI_MODEL': 'do-not-use', 'OPENAI_API_KEY': 'SYNTHETIC-NOT-A-CREDENTIAL',
            'OPENAI_BASE_URL': 'https://synthetic-not-an-endpoint.invalid',
        }
        service = self.resolver()
        raw = spec(reasoning_effort='high')
        baseline = self.resolve(raw, resolver=service)
        with patch.dict(os.environ, environment, clear=True), \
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
                ('deepseek-flash', {}, 'valid'),
                (spec(thinking={'type': 'disabled'}), {}, 'valid'),
                (spec(thinking={'type': 'disabled'}, reasoning_effort='none'), {}, 'valid'),
                (spec('deepseek-v4-pro', thinking={'type': 'enabled'}, reasoning_effort='max'), {}, 'valid'),
                (spec('deepseek-v4-flash', reasoning_effort='medium'), {}, 'valid'),
                (spec('deepseek-v4-flash-vision-exp', reasoning_effort='xhigh'), {}, 'valid'),
                (spec(reasoning_effort='ultra'), {}, 'valid'),
                (spec('deepseek-future-2099', reasoning_effort='low'), {}, 'valid'),
                (spec('deepseek-reasoner', thinking={'type': 'enabled'}), {}, 'valid'),
                (spec(thinking={'type': 'enabled'}, reasoning_effort='none'), {}, 'invalid'),
                ('bad!', {}, 'invalid'),
                ('deepseek-flash', {'unknown_model_policy': 'bad'}, 'plugin_error'),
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
        (package / 'provider_plugins/deepseek_data/capabilities.json').write_text('{}', encoding='utf-8')
        with patch('queuetie.provider_discovery._PACKAGE_DIRECTORY', package):
            result = self.resolve()
        self.assertEqual((result.resolution.status, result.resolution.reason), ('plugin_error', 'import_failed'))
        self.assertIsNone(result.resolution.description)

    def test_missing_packaged_table_is_rejected_before_worker_launch(self):
        package = self.copied_package()
        (package / 'provider_plugins/deepseek_data/capabilities.json').unlink()
        with patch('queuetie.provider_discovery._PACKAGE_DIRECTORY', package), \
             patch.object(AuthorizedArtifact, 'execute', side_effect=AssertionError('executed')):
            result = self.resolve()
        self.assertEqual((result.resolution.status, result.resolution.reason),
                         ('plugin_error', 'provider_artifact_error'))
        self.assertIsNone(result.resolution.description)
        self.assertIsNone(result.provenance['worker'])

    def test_missing_declaration_entry_cannot_fall_back_to_live_package_data(self):
        package = self.copied_package()
        declaration = package / 'provider_plugins/deepseek.provider.json'
        data = json.loads(declaration.read_text(encoding='utf-8'))
        data['files'].remove('deepseek_data/capabilities.json')
        declaration.write_text(json.dumps(data), encoding='utf-8')
        self.assertTrue((package / 'provider_plugins/deepseek_data/capabilities.json').exists())
        with patch('queuetie.provider_discovery._PACKAGE_DIRECTORY', package):
            result = self.resolve()
        self.assertEqual((result.resolution.status, result.resolution.reason), ('plugin_error', 'import_failed'))
        self.assertIsNone(result.resolution.description)

    def test_revisioned_data_change_invalidates_captured_artifact(self):
        package = self.copied_package()
        with patch('queuetie.provider_discovery._PACKAGE_DIRECTORY', package):
            artifact = self.auth().artifact
            path = package / 'provider_plugins/deepseek_data/capabilities.json'
            path.write_bytes(path.read_bytes() + b'\n')
            with self.assertRaises(ArtifactError) as raised:
                recheck_artifact(artifact)
            self.assertEqual(raised.exception.code, 'artifact_changed')

    def test_symlinked_capability_data_is_rejected_before_worker_launch(self):
        package = self.copied_package()
        path = package / 'provider_plugins/deepseek_data/capabilities.json'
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
                         if candidate.provider_id == 'deepseek')
        resolver = self.resolver(disabled_candidates=[candidate.candidate_id])
        with patch.object(AuthorizedArtifact, 'execute', side_effect=AssertionError('executed')), \
             patch.object(provider_worker.subprocess, 'Popen', side_effect=AssertionError('launched')):
            result = self.resolve(resolver=resolver)
            self.assertEqual((result.resolution.status, result.resolution.reason),
                             ('unvalidated', 'provider_disabled'))
            for mode in ('skip', 'inspect'):
                result = self.resolver().resolve({'provider': 'deepseek', 'spec': 'bad!'}, mode=mode)
                self.assertEqual(result.resolution.status, 'unchecked')
                self.assertIsNone(result.provenance)

    def test_cancel_before_worker_is_not_a_valid_description(self):
        token = CancellationToken()
        token.cancel()
        with patch.object(provider_worker.subprocess, 'Popen', side_effect=AssertionError('launched')):
            result = self.resolver().resolve({'provider': 'deepseek', 'spec': 'deepseek-flash'}, cancellation=token)
        self.assertEqual(result.resolution.reason, 'worker_cancelled')
        self.assertIsNone(result.resolution.description)

    def test_untrusted_project_lookalike_cannot_replace_bundled_deepseek(self):
        external = self.root / 'external'
        external.mkdir()
        (external / 'deepseek.py').write_text('raise RuntimeError("must not import")\n', encoding='utf-8')
        resolver = self.resolver(discovery={
            'directories': [str(external)], 'include_user': False, 'include_entry_points': False,
        })
        result = self.resolve(resolver=resolver)
        self.assertEqual(result.resolution.status, 'valid', result.to_dict())
        self.assertEqual(result.provenance['source'], 'bundled')
        self.assertFalse(result.provenance['selection']['explicit_external_replacement'])
        self.assertFalse(self.store.directory.exists())


if __name__ == '__main__':
    unittest.main()
