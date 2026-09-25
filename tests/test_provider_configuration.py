"""15.06: native data/precedence, bounded user inputs and provider-only settings."""
from __future__ import annotations

from contextlib import redirect_stderr, redirect_stdout
from dataclasses import FrozenInstanceError
import datetime
import importlib
import io
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import tomllib
import unittest
from unittest.mock import patch

from queuetie.config import Config, DEFAULT_FILES
from queuetie.errors import TaskError
from queuetie.operations import initialize
from queuetie.provider_configuration import (capture_provider_configuration, resolve_provider_configuration)
from queuetie.provider_limits import WorkerLimits
from queuetie.configuration_schema import (CONFIG_MAX_BYTES, ProviderConfigurationError,
    ProviderSettings, parse_provider_settings, provider_settings_toml)

ROOT = Path(__file__).resolve().parents[1]
ONE = 'file:' + '1' * 64
TWO = 'entry_point:' + '2' * 64
THREE = 'bundled:' + '3' * 64


class ProviderConfigurationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='qt provider config Ω ')
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.project = self.root / 'project'; self.project.mkdir(mode=0o700)
        self.user = self.root / 'user'; self.user.mkdir(mode=0o700)
        self.env = {'HOME': str(self.user), 'XDG_CONFIG_HOME': str(self.user / 'config')}
        self.user_path = self.user / 'config/queuetie/queuetie.toml'

    def write(self, path, content):
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        path.write_bytes(content if type(content) is bytes else content.encode('utf-8'))
        path.chmod(0o600)
        return path

    def project_config(self, text=''):
        self.write(self.project / 'queuetie.toml', 'schema = 1\n' + text)
        return Config.load(self.project)

    def capture(self, **kwargs):
        return capture_provider_configuration(project=Config.load(self.project),
                                                environment=self.env, **kwargs)

    def resolve(self, **kwargs):
        return resolve_provider_configuration(project_root=self.project, environment=self.env, **kwargs)

    def error(self, reason, fn):
        with self.assertRaises(ProviderConfigurationError) as caught:
            fn()
        self.assertEqual(caught.exception.reason, reason)
        self.assertEqual(caught.exception.details['category'], 'provider_configuration')
        return caught.exception

    def test_absent_table_and_all_builtin_values(self):
        config = Config.load(self.project)
        self.assertEqual(config.providers.as_dict(), {})
        r = self.capture()
        self.assertEqual(r.authoring_policy, 'auto')
        self.assertEqual(r.limits, WorkerLimits())
        self.assertEqual(r.bindings, ())
        self.assertEqual(r.disabled_candidates, ())
        self.assertEqual(r.for_provider('missing'), {})
        self.assertTrue(r.as_dict()['discovery']['include_entry_points'])
        self.assertFalse(self.user_path.exists())
        self.assertEqual(len(r.sources), 2)
        r.assert_current()

    def test_toml_roundtrip_preserves_astral_keys_values_and_literal_escapes(self):
        value = {'settings': {'example': {'🧠': ['reasoning 🧠',
            '\\ud83e\\udde0', '\\U0001f9e0', 'quote" slash\\ Ω\r\n\t\x7f\u202e']}}}
        layer = parse_provider_settings(value)
        text = provider_settings_toml(layer)
        self.assertTrue(text.isascii())
        self.assertIn('\\U0001f9e0', text)
        self.assertEqual(tomllib.loads(text)['providers'], value)
        config = Config(self.project, dict(DEFAULT_FILES), providers=layer)
        self.write(self.project / 'queuetie.toml', config.text())
        self.assertEqual(Config.load(self.project).providers.as_dict(), value)

    def test_toml_roundtrip_unicode_scalar_boundaries_and_controls(self):
        for code in (1, 8, 9, 10, 12, 13, 31, 32, 34, 92, 127, 128,
                     0xd7ff, 0xe000, 0xffff, 0x10000, 0x10ffff):
            with self.subTest(code=hex(code)):
                value = {'settings': {'example': {chr(code): chr(code)}}}
                text = provider_settings_toml(parse_provider_settings(value))
                self.assertTrue(text.isascii())
                self.assertEqual(tomllib.loads(text)['providers'], value)

    def test_false_empty_zero_and_absence_remain_distinct(self):
        layer = parse_provider_settings({'discovery': {'include_user': False, 'directories': []},
            'limits': {'capture_max_bytes': 0}, 'settings': {'example': {'enabled': False, 'list': []}}})
        self.assertFalse(layer.as_dict()['discovery']['include_user'])
        self.assertNotEqual(layer.fingerprint, ProviderSettings().fingerprint)
        value = self.resolve(project=layer)
        self.assertEqual(value.limits.capture_max_bytes, 0)
        self.assertFalse(value.for_provider('example')['enabled'])

    def test_exact_provider_identifiers_and_candidate_ids(self):
        for provider in ('', 'UPPER', 'é', '../x', 'a' * 65, 'a.b', ' a'):
            with self.subTest(provider=provider):
                self.error('invalid_provider_id', lambda: parse_provider_settings({'settings': {provider: {}}}))
        for candidate in ('anything', 'file:x', 'file:' + 'F' * 64, '../path', True):
            with self.subTest(candidate=candidate):
                self.error('invalid_candidate_id', lambda: parse_provider_settings({'bindings': {'example': candidate}}))
        layer = parse_provider_settings({'bindings': {'a_' + '1' * 62: ONE, 'example': TWO}})
        self.assertEqual(len(layer.as_dict()['bindings']), 2)

    def test_unknown_and_authorization_fields_rejected_in_every_layer(self):
        for source in ('project', 'user', 'invocation'):
            for field in ('trust', 'trust_all', 'approvals', 'trust_store', 'credentials',
                          'model_default', 'provider', 'disabled', 'allow_replacement'):
                with self.subTest(source=source, field=field):
                    self.error('unknown_fields', lambda: parse_provider_settings({field: {}}, source=source))
            for field in ('bundled', 'bundled_root', 'trust_directories'):
                with self.subTest(source=source, field=field):
                    self.error('unknown_fields', lambda: parse_provider_settings({'discovery': {field: False}}, source=source))

    def test_wrong_tables_and_lists_are_structural_errors(self):
        for data in (None, [], False, {'settings': []}, {'bindings': 'x'}, {'limits': None},
                     {'settings': {'example': []}}, {'discovery': {'include_user': 1}},
                     {'discovery': {'directories': '/tmp'}}, {'disabled_candidates': [1]},
                     {'authoring_policy': 'Auto'}, {'authoring_policy': True}):
            with self.subTest(data=data), self.assertRaises(ProviderConfigurationError):
                parse_provider_settings(data)
        for field in ('disabled_candidates',):
            self.error('duplicate_values', lambda: parse_provider_settings({field: [ONE, ONE]}))
        self.error('duplicate_values', lambda: parse_provider_settings({'discovery': {'directories': ['x', 'x']}}))

    def test_native_settings_are_finite_json_not_datetime_or_arbitrary_types(self):
        for value in (datetime.date.today(), datetime.time(), math.inf, math.nan, (1,), object(), None):
            with self.subTest(type=type(value)), self.assertRaises(ProviderConfigurationError):
                parse_provider_settings({'settings': {'example': {'value': value}}})
        recursive = {}; recursive['cycle'] = recursive
        with self.assertRaises(ProviderConfigurationError):
            parse_provider_settings({'settings': {'example': recursive}})

    def test_provider_settings_limits_include_utf8_escaping_and_depth(self):
        for value in ('x' * 65536, 'Ω' * 12000):
            with self.subTest(size=len(value)), self.assertRaises(ProviderConfigurationError):
                parse_provider_settings({'settings': {'example': {'value': value}}})
        nested = {}
        for _ in range(20): nested = {'nested': nested}
        with self.assertRaises(ProviderConfigurationError):
            parse_provider_settings({'settings': {'example': nested}})
        with self.assertRaises(ProviderConfigurationError):
            parse_provider_settings({'settings': {f'p{i}': {} for i in range(129)}})

    def test_combined_location_report_overflow_is_a_configuration_error(self):
        layers = {}
        for source in ('user', 'project', 'invocation'):
            directories = ['/tmp/absent-config-' + source + f'-{i}/' +
                           ('x' * 180 + '/') * 20 for i in range(45)]
            layers[source] = {'discovery': {'directories': directories,
                              'include_user': False, 'include_entry_points': False}}
            parse_provider_settings(layers[source], source=source)
        error = self.error('effective_configuration_too_large', lambda: self.resolve(**layers))
        self.assertEqual(error.source, 'effective')
        self.assertNotIn('absent-config', str(error))

    def test_combined_provider_settings_cannot_evade_per_provider_budget(self):
        for data in ({'a': 'a' * 40000}, {'b': 'b' * 40000}):
            parse_provider_settings({'settings': {'example': data}})
        self.error('invalid_json_settings', lambda: self.resolve(
            user={'settings': {'example': {'a': 'a' * 40000}}},
            project={'settings': {'example': {'b': 'b' * 40000}}}))

    def test_secret_like_fields_blocked_recursively_without_values_in_errors(self):
        for key in ('api_key', 'apiKey', 'API-KEY', 'ＡＰＩ＿ＫＥＹ', 'auth', 'access_token',
                    'password', 'client_secret', 'privateKey', 'credentials', 'headers',
                    'environment', 'provider_api_key'):
            data = {'settings': {'example': {'options': [{'nested': {key: 'DO-NOT-ECHO-123'}}]}}}
            with self.subTest(key=key):
                error = self.error('prohibited_secret_setting', lambda: parse_provider_settings(data))
                self.assertNotIn('DO-NOT-ECHO', str(error) + json.dumps(error.details))
                self.assertNotIn(key, str(error))

    def test_obvious_secret_values_are_rejected_without_relying_on_keys(self):
        for value in ('Bearer do-not-echo', 'Basic do-not-echo',
                      'https://someone:do-not-echo@example.invalid/path',
                      '-----BEGIN PRIVATE KEY-----\ndo-not-echo',
                      '-----BEGIN RSA PRIVATE KEY-----\ndo-not-echo'):
            with self.subTest(value=value):
                e = self.error('prohibited_secret_value', lambda: parse_provider_settings({'settings': {'example': {'x': value}}}))
                self.assertNotIn('do-not-echo', str(e))

    def test_nonsecret_token_options_and_literal_strings_survive_exactly(self):
        values = {'max_tokens': 100, 'temperature': 0.5, 'literal': '\ufeff  Ω\r\n${HOME}\x1b\u202e',
                  'nested': {'label': 'two words'}, 'enabled': True}
        self.assertEqual(parse_provider_settings({'settings': {'example': values}}).as_dict()['settings']['example'], values)
        self.error('nul_not_supported', lambda: parse_provider_settings({'settings': {'example': {'x': 'a\0b'}}}))

    def test_layer_payloads_are_detached_and_frozen(self):
        data = {'settings': {'example': {'x': [1]}}}
        layer = parse_provider_settings(data)
        data['settings']['example']['x'].append(2)
        layer.as_dict()['settings']['example']['x'].append(3)
        self.assertEqual(layer.as_dict()['settings']['example']['x'], [1])
        with self.assertRaises(FrozenInstanceError): layer.source = 'user'
        self.error('configuration_source_mismatch', lambda: self.resolve(user=layer))

    def test_user_project_invocation_precedence_for_each_scalar(self):
        user = {'authoring_policy': 'required', 'discovery': {'include_user': False, 'include_entry_points': False}}
        project = {'authoring_policy': 'auto', 'discovery': {'include_user': True}}
        invocation = {'authoring_policy': 'skip', 'discovery': {'include_entry_points': True}}
        self.assertEqual(self.resolve(user=user).authoring_policy, 'required')
        self.assertEqual(self.resolve(user=user, project=project).authoring_policy, 'auto')
        result = self.resolve(user=user, project=project, invocation=invocation)
        self.assertEqual(result.authoring_policy, 'skip')
        self.assertTrue(result.as_dict()['discovery']['include_user'])
        self.assertTrue(result.as_dict()['discovery']['include_entry_points'])
        self.assertEqual(result.as_dict()['origins']['authoring_policy'], 'invocation')

    def test_provider_option_merge_replaces_nested_values_not_whole_provider(self):
        r = self.resolve(user={'settings': {'example': {'a': 1, 'b': {'old': 1, 'kept': 2}}, 'other': {'c': 3}}},
            project={'settings': {'example': {'b': {'new': 4}}}},
            invocation={'settings': {'example': {'a': 10}}})
        self.assertEqual(r.for_provider('example'), {'a': 10, 'b': {'new': 4}})
        self.assertEqual(r.for_provider('other'), {'c': 3})
        self.assertEqual(r.for_provider('missing'), {})
        self.assertEqual(set(r.worker_options('example')), {'config', 'user_limits'})
        self.assertEqual(r.worker_options('example')['config'], {'a': 10, 'b': {'new': 4}})

    def test_reports_and_worker_options_do_not_mutate_effective_settings(self):
        r = self.resolve(project={'settings': {'example': {'x': [1]}}})
        fingerprint = r.fingerprint
        r.as_dict()['settings']['example']['x'].append(2)
        r.for_provider('example')['x'].append(3)
        r.worker_options('example')['config'].clear()
        self.assertEqual(r.for_provider('example'), {'x': [1]})
        self.assertEqual(r.fingerprint, fingerprint)
        with self.assertRaises(FrozenInstanceError): r.sources = ()
        self.error('invalid_provider_id', lambda: r.for_provider('../x'))

    def test_setting_fingerprints_exclude_other_providers_and_include_exact_text(self):
        a = self.resolve(project={'settings': {'example': {'a': 1, 'b': 'Ω\r\n'}, 'other': {'x': 1}}})
        b = self.resolve(project={'settings': {'other': {'x': 2}, 'example': {'b': 'Ω\r\n', 'a': 1}}})
        c = self.resolve(project={'settings': {'example': {'a': 1, 'b': 'Ω\n'}}})
        self.assertEqual(a.settings_fingerprint('example'), b.settings_fingerprint('example'))
        self.assertNotEqual(a.fingerprint, b.fingerprint)
        self.assertNotEqual(a.settings_fingerprint('example'), c.settings_fingerprint('example'))
        self.assertNotEqual(a.settings_fingerprint('missing'), a.settings_fingerprint('another'))

    def test_binding_precedence_is_per_provider_with_visible_origin(self):
        r = self.resolve(user={'bindings': {'example': ONE, 'other': TWO}},
            project={'bindings': {'example': TWO}}, invocation={'bindings': {'example': THREE}})
        bindings = {b.provider_id: b for b in r.bindings}
        self.assertEqual(bindings['example'].candidate_id, THREE)
        self.assertEqual(bindings['example'].source, 'invocation')
        self.assertEqual(bindings['other'].candidate_id, TWO)
        self.assertEqual(bindings['other'].source, 'user')

    def test_disabling_accumulates_and_empty_higher_layers_do_not_reenable(self):
        r = self.resolve(user={'disabled_candidates': [ONE]}, project={'disabled_candidates': [TWO]},
                         invocation={'disabled_candidates': []})
        self.assertEqual(r.disabled_candidates, tuple(sorted([ONE, TWO])))

    def test_user_ceilings_and_project_limits_then_invocation_override(self):
        r = self.resolve(user={'limits': {'timeout_seconds': 20, 'capture_max_bytes': 1000}},
                         project={'limits': {'timeout_seconds': 2, 'capture_max_bytes': 500}},
                         invocation={'limits': {'timeout_seconds': 4}})
        self.assertEqual(r.limits.timeout_seconds, 4)
        self.assertEqual(r.limits.capture_max_bytes, 500)
        self.assertEqual(r.user_ceilings.timeout_seconds, 20)

    def test_raised_project_limits_rejected_even_when_masked_by_invocation(self):
        error = self.error('execution_ceiling_exceeded', lambda: self.resolve(
            user={'limits': {'timeout_seconds': 2}}, project={'limits': {'timeout_seconds': 3}},
            invocation={'limits': {'timeout_seconds': 1}}))
        self.assertEqual(error.source, 'project')
        self.error('execution_ceiling_exceeded', lambda: self.resolve(invocation={'limits': {'timeout_seconds': 6}}))

    def test_every_execution_ceiling_is_enforced(self):
        user = {'timeout_seconds': 2, 'spec_max_bytes': 100, 'result_max_bytes': 500,
                'capture_max_bytes': 100, 'description_max_depth': 4}
        for name, value in user.items():
            for source in ('project', 'invocation'):
                with self.subTest(name=name, source=source):
                    self.error('execution_ceiling_exceeded', lambda: self.resolve(
                        user={'limits': user}, **{source: {'limits': {name: value + 1}}}))

    def test_cleanup_is_user_only_and_never_shortened_by_project_timeout(self):
        user = {'limits': {'terminate_grace_seconds': 1, 'reap_timeout_seconds': 2}}
        result = self.resolve(user=user, project={'limits': {'timeout_seconds': 0.01}})
        self.assertEqual(result.limits.terminate_grace_seconds, 1)
        self.assertEqual(result.limits.reap_timeout_seconds, 2)
        for source in ('project', 'invocation'):
            for name in ('terminate_grace_seconds', 'reap_timeout_seconds'):
                self.error('unknown_fields', lambda: self.resolve(**{source: {'limits': {name: 0.1}}}))

    def test_invalid_limit_values_never_gain_authority_from_precedence(self):
        for value in (True, False, 0, -1, 301, '3', None, math.nan, math.inf):
            with self.subTest(value=value), self.assertRaises(ProviderConfigurationError):
                self.resolve(user={'limits': {'timeout_seconds': value}}, project={'limits': {'timeout_seconds': 1}})
        for field in ('spec_max_bytes', 'result_max_bytes', 'capture_max_bytes', 'description_max_depth'):
            with self.subTest(field=field):
                self.error('invalid_execution_limit', lambda: self.resolve(user={'limits': {field: True}}))

    def test_directories_accumulate_and_bind_project_relative_paths(self):
        result = self.resolve(user={'discovery': {'directories': [str(self.user / 'extra')]}},
            project={'discovery': {'directories': ['local']}},
            invocation={'discovery': {'directories': [str(self.user / 'extra'), str(self.user / 'more')]}})
        locations = result.file_locations.as_dict()['roots']
        self.assertIn(str(self.project / 'local'), [r['path'] for r in locations])
        self.assertIn(str(self.user / 'extra'), [r['path'] for r in locations])
        self.assertIn(str(self.user / 'more'), [r['path'] for r in locations])
        self.assertEqual(len([r for r in locations if r['path'] == str(self.user / 'extra')]), 1)

    def test_directory_inputs_reject_implicit_cwd_shell_and_traversal(self):
        for source in ('user', 'invocation'):
            self.error('absolute_directory_required', lambda: self.resolve(**{source: {'discovery': {'directories': ['relative']}}}))
        for value in ('../x', '~/providers', '${HOME}/providers', '', 'a\0b', 'a\nb', 'a\\b'):
            with self.subTest(value=value), self.assertRaises(ProviderConfigurationError):
                self.resolve(project={'discovery': {'directories': [value]}})
        self.error('project_root_required', lambda: resolve_provider_configuration(project={'discovery': {'directories': ['local']}}))

    def test_capture_does_not_retarget_on_environment_or_cwd_changes(self):
        env = dict(self.env)
        result = resolve_provider_configuration(project_root=self.project, environment=env,
                                                project={'discovery': {'directories': ['local']}})
        before = result.as_dict()
        env['HOME'] = '/nowhere'; env['XDG_CONFIG_HOME'] = '/elsewhere'
        with patch('os.getcwd', return_value='/different'):
            self.assertEqual(result.as_dict(), before)

    def test_explicit_discovery_always_retains_bundled_root_without_importing(self):
        from queuetie.provider_discovery import bundled_provider_directory
        folder = self.project / 'plugins'; folder.mkdir()
        self.write(folder / 'broken.py', 'raise RuntimeError("must not execute")\ninvalid Python @@@\n')
        r = self.resolve(project={'discovery': {'directories': ['plugins'], 'include_user': False, 'include_entry_points': False}})
        with patch.object(importlib, 'import_module', side_effect=AssertionError('import')), patch.object(subprocess, 'Popen', side_effect=AssertionError('spawn')):
            found = r.discover()
            registry = r.registry(found)
        self.assertEqual([x.path for x in found.roots if x.required], [str(bundled_provider_directory())])
        candidate, = [x for x in registry.candidates if x.provider_id == 'broken']
        self.assertFalse(candidate.trusted)
        self.assertEqual(registry.inspect_provider('broken')['reason'], 'provider_untrusted')

    def test_registry_adapter_applies_disabled_and_binding_without_approval(self):
        folder = self.project / 'plugins'; folder.mkdir()
        self.write(folder / 'example.py', 'raise RuntimeError("do not load")')
        r = self.resolve(project={'discovery': {'directories': ['plugins'], 'include_user': False, 'include_entry_points': False}})
        found = r.discover()
        candidate, = [c for c in found.candidates if c.provider_id == 'example']
        configured = self.resolve(project={'bindings': {'example': candidate.candidate_id},
                                            'disabled_candidates': [candidate.candidate_id]})
        row = configured.registry(found).inspect_provider('example')
        self.assertNotEqual(row['status'], 'selected')
        self.assertFalse(any(c.trusted for c in configured.registry(found).candidates if c.provider_id == 'example'))

    def test_user_native_toml_and_project_native_toml_merge(self):
        self.write(self.user_path, 'schema=1\n[providers]\nauthoring_policy="required"\n[providers.settings.example]\na=1\nb=2\n')
        self.project_config('[providers.settings.example]\nb=3\n')
        result = self.capture(invocation={'settings': {'example': {'c': 4}}})
        self.assertEqual(result.for_provider('example'), {'a': 1, 'b': 3, 'c': 4})
        self.assertEqual(result.authoring_policy, 'required')
        self.assertEqual(result.sources[1].path, str(self.user_path))
        self.assertEqual(len(result.capture_fingerprint), 64)
        result.assert_current()

    def test_home_fallback_for_user_config_and_bad_xdg_location(self):
        fallback = self.user / '.config/queuetie/queuetie.toml'
        self.write(fallback, 'schema=1\n[providers]\nauthoring_policy="skip"\n')
        result = capture_provider_configuration(environment={'HOME': str(self.user), 'XDG_CONFIG_HOME': 'relative'})
        self.assertEqual(result.authoring_policy, 'skip')
        self.assertEqual(result.sources[0].path, str(fallback))
        self.assertTrue(result.file_locations.issues)

    def test_explicit_user_path_and_user_capture_opt_out(self):
        special = self.user / 'custom.toml'; self.write(special, 'schema=1\n[providers]\nauthoring_policy="skip"\n')
        self.assertEqual(self.capture(user_config_path=special).authoring_policy, 'skip')
        self.assertEqual(self.capture(load_user=False).authoring_policy, 'auto')
        self.error('invalid_user_capture_options', lambda: self.capture(load_user=False, user_config_path=special))
        self.error('invalid_configuration_path', lambda: self.capture(user_config_path='relative.toml'))

    def test_project_cannot_be_promoted_to_user_configuration(self):
        path = self.project / 'fake-user.toml'; self.write(path, 'schema=1\n[providers.limits]\ntimeout_seconds=300\n')
        self.error('project_cannot_supply_user_configuration', lambda: self.capture(user_config_path=path))
        link = self.user / 'link'; link.symlink_to(self.project, target_is_directory=True)
        with self.assertRaises(ProviderConfigurationError): self.capture(user_config_path=link / 'fake-user.toml')

    def test_user_config_symlinks_fifo_directories_and_hardlinks_fail(self):
        target = self.user / 'target'; self.write(target, 'schema=1\n')
        self.user_path.parent.mkdir(parents=True, mode=0o700)
        for kind in ('symlink', 'fifo', 'directory', 'hardlink'):
            with self.subTest(kind=kind):
                if kind == 'symlink': self.user_path.symlink_to(target)
                elif kind == 'fifo': os.mkfifo(self.user_path)
                elif kind == 'directory': self.user_path.mkdir()
                else: os.link(target, self.user_path)
                try:
                    with self.assertRaises(ProviderConfigurationError): self.capture()
                finally:
                    if kind == 'directory': self.user_path.rmdir()
                    else: self.user_path.unlink()

    def test_user_writable_file_and_ancestor_are_rejected_without_repair(self):
        self.write(self.user_path, 'schema=1\n')
        for path in (self.user_path, self.user_path.parent):
            original = path.stat().st_mode & 0o777
            path.chmod(original | 0o020)
            try:
                self.error('unsafe_user_configuration', lambda: self.capture())
                self.assertEqual(path.stat().st_mode & 0o777, original | 0o020)
            finally: path.chmod(original)

    def test_missing_sources_stay_read_only_and_creation_invalidates_receipt(self):
        before = sorted(p.relative_to(self.root) for p in self.root.rglob('*'))
        result = self.capture()
        self.assertEqual(sorted(p.relative_to(self.root) for p in self.root.rglob('*')), before)
        self.write(self.user_path, 'schema=1\n')
        e = self.error('configuration_changed', result.assert_current)
        self.assertEqual(e.code, 'conflict')

    def test_file_replacement_deletion_and_permission_changes_invalidate_capture(self):
        self.project_config('[providers.settings.example]\nx=1\n')
        for change in ('replace', 'delete', 'mode'):
            self.write(self.user_path, 'schema=1\n')
            captured = self.capture()
            if change == 'replace':
                other = self.write(self.user_path.with_suffix('.new'), 'schema=1\n')
                os.replace(other, self.user_path)
            elif change == 'delete': self.user_path.unlink()
            else: self.user_path.chmod(0o644)
            with self.subTest(change=change): self.error('configuration_changed', captured.assert_current)

    def test_project_change_before_capture_fails_instead_of_using_stale_data(self):
        original = self.project_config('[providers.settings.example]\nx=1\n')
        self.project_config('[providers.settings.example]\nx=2\n')
        e = self.error('configuration_changed', lambda: capture_provider_configuration(project=original, environment=self.env))
        self.assertEqual(e.code, 'conflict')

    def test_comment_only_changes_change_capture_not_effective_fingerprint(self):
        self.write(self.user_path, 'schema=1\n[providers.settings.example]\nx=1\n')
        a = self.capture()
        self.write(self.user_path, '# new comment\nschema=1\n[providers.settings.example]\nx=1\n')
        b = self.capture()
        self.assertEqual(a.fingerprint, b.fingerprint)
        self.assertEqual(a.settings_fingerprint('example'), b.settings_fingerprint('example'))
        self.assertNotEqual(a.capture_fingerprint, b.capture_fingerprint)
        self.error('configuration_changed', a.assert_current)

    def test_change_during_user_file_read_detected(self):
        self.write(self.user_path, 'schema=1\n')
        original = os.read
        changed = False
        def read(fd, amount):
            nonlocal changed
            out = original(fd, amount)
            if out and not changed:
                changed = True
                self.write(self.user_path, 'schema=1\n# changed')
            return out
        with patch('queuetie.provider_configuration.os.read', side_effect=read):
            self.error('configuration_changed', lambda: self.capture())
        self.assertTrue(changed)

    def test_user_parse_schema_duplicate_keys_and_toml_types_fail_without_echo(self):
        cases = ('schema=2\n', '[providers]\n', 'schema=true\n', 'schema=1\n[files]\nx="y"\n',
                 'schema=1\n[providers]\nsecret="not-echoed"\nsecret="not-echoed"\n',
                 'schema=1\n[providers.settings.example]\nx=1979-05-27\n',
                 'schema=1\n[providers.settings.example]\nx=inf\n', b'\xff')
        for text in cases:
            self.write(self.user_path, text)
            with self.subTest(text=text), self.assertRaises(ProviderConfigurationError) as caught: self.capture()
            self.assertNotIn('not-echoed', str(caught.exception))

    def test_user_and_project_files_bounded_before_parsing(self):
        huge = b'#' + b'x' * CONFIG_MAX_BYTES
        self.write(self.user_path, huge)
        self.error('configuration_too_large', lambda: self.capture())
        self.write(self.project / 'queuetie.toml', huge)
        with self.assertRaises(TaskError): Config.load(self.project)
        self.assertFalse((self.project / '.task-state.lock').exists())

    def test_project_config_roundtrip_exact_decoded_data_and_init_retains_raw(self):
        values = {'settings': {'example': {'value': '\ufeff Ω\r\n\x1b\u202e\x7f', 'quote': '"\\',
                  'list': [True, 1, 1.5, {'yes': False}]}}, 'bindings': {'example': ONE}}
        config = Config(self.project, dict(DEFAULT_FILES), providers=values)
        text = config.text()
        self.assertEqual(tomllib.loads(text)['providers'], values)
        raw = ('# custom layout\r\n' + text.replace('\n', '\r\n')).encode('utf-8')
        self.write(self.project / 'queuetie.toml', raw)
        initialized = initialize(self.project)
        self.assertEqual(initialized.config.providers.as_dict(), values)
        self.assertEqual((self.project / 'queuetie.toml').read_bytes(), raw)

    def test_fresh_config_import_does_not_import_discovery_trust_or_workers(self):
        self.project_config('[providers.settings.example]\nunknown_option="opaque"\n')
        code = ('import sys; from pathlib import Path; from queuetie.config import Config; '
                'c=Config.load(Path(sys.argv[1])); assert c.providers.as_dict(); '
                'assert not any(n.startswith(("queuetie.provider", "queuetie.plugins")) '
                'for n in sys.modules), sorted(sys.modules)')
        r = subprocess.run([sys.executable, '-B', '-c', code, str(self.project)],
            env=dict(os.environ, PYTHONPATH=str(ROOT / 'src')), text=True, capture_output=True, timeout=20)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_core_and_provider_entry_points_share_json_and_limit_identities(self):
        from queuetie import strict_json, provider_json, execution_limits, provider_limits
        for name in provider_json.__all__:
            self.assertIs(getattr(provider_json, name), getattr(strict_json, name))
        self.assertIs(provider_limits.WorkerLimits, execution_limits.WorkerLimits)
        self.assertIs(provider_limits.resolve_worker_limits, execution_limits.resolve_worker_limits)
        limits = execution_limits.WorkerLimits(timeout_seconds=2)
        self.assertIs(type(provider_limits.resolve_worker_limits(user=limits)), execution_limits.WorkerLimits)
        self.assertEqual(provider_json.decode_json_object(b'{"a":1}'), {'a': 1})

    def test_ordinary_cli_ignores_user_config_and_does_not_discover_providers(self):
        from queuetie.cli import main
        from queuetie import provider_discovery, provider_trust
        self.write(self.user_path, 'broken @@@')
        self.project_config('[providers]\nauthoring_policy="required"\n[providers.settings.other]\nsemantic_error="not checked"\n')
        for args in (['init'], ['add', '01.01', '--title', 'Raw', '--model-validation', 'skip', '--model-provider', 'missing', '--model-spec', 'opaque'],
                     ['status', '01.01'], ['plan'], ['sync'], ['check', '--generated']):
            with self.subTest(args=args), patch.dict(os.environ, self.env), \
                 patch.object(provider_discovery, 'discover_providers', side_effect=AssertionError('discovery')), \
                 patch.object(provider_trust.UserTrustStore, 'inspect', side_effect=AssertionError('trust')), \
                 redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err:
                self.assertEqual(main(['--root', str(self.project), *args, '--json']), 0, err.getvalue())
                self.assertTrue(json.loads(out.getvalue())['ok'])
        with self.assertRaises(ProviderConfigurationError): self.capture()

    def test_invalid_native_project_never_writes_tracker_or_echoes_credentials(self):
        from queuetie.cli import main
        self.write(self.project / 'queuetie.toml', 'schema=1\n[providers.settings.example]\napi_key="DO-NOT-ECHO"\n')
        with redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err:
            self.assertEqual(main(['--root', str(self.project), 'init', '--json']), 2)
        self.assertEqual(out.getvalue(), '')
        self.assertNotIn('DO-NOT-ECHO', err.getvalue())
        self.assertEqual(json.loads(err.getvalue())['error']['details']['reason'], 'prohibited_secret_setting')
        self.assertEqual({p.name for p in self.project.iterdir()}, {'queuetie.toml'})

    def test_configuration_capture_never_reads_provider_code_or_starts_processes(self):
        self.project_config('[providers.discovery]\ndirectories=["plugins"]\n[providers.settings.example]\nmode="local"\n')
        folder = self.project / 'plugins'; folder.mkdir()
        os.mkfifo(folder / 'example.py')
        with patch.object(importlib, 'import_module', side_effect=AssertionError('import')), \
             patch.object(subprocess, 'Popen', side_effect=AssertionError('spawn')):
            r = self.capture()
            self.assertEqual(r.for_provider('example'), {'mode': 'local'})
            r.assert_current()
