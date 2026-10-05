"""20.02 runtime plugin against the independent, unchanged 20.01 Kimi corpus.

Public worker/conformance execution lives in test_kimi_provider_integration.py.
These tests exercise the actual public plugin and strict host result boundary;
the test-only interpreter is used solely to validate the closed description.
"""
import ast
from contextlib import ExitStack
from copy import deepcopy
import hashlib
import io
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
from types import MappingProxyType
import unittest
from unittest.mock import patch

from kimi_grammar_contract import CONTROL_ORDER, FIXTURES, KNOWLEDGE, OPTION_ORDER, PROFILE, validate_description
from queuetie.provider_api import Diagnostic, InvalidModelSpecError, InvalidProviderConfigError, ModelSpecResult
from queuetie.provider_contract import validate_plugin, validate_plugin_module
from queuetie.provider_results import result_from_exception, result_from_plugin
from queuetie.provider_plugins import kimi


ROOT = Path(__file__).resolve().parents[1]
CASES = json.loads((FIXTURES / 'cases.json').read_text(encoding='utf-8'))['cases']
MESSAGES = json.loads((FIXTURES / 'diagnostics-v1.json').read_text(encoding='utf-8'))


def spec(model='kimi-k3', **options):
    return json.dumps({'model': model, **options}, ensure_ascii=True, separators=(',', ':'))


class KimiProviderTests(unittest.TestCase):
    def parse(self, raw='kimi-k3', config=None):
        return kimi.plugin.parse_model_spec(raw, config={} if config is None else config)

    def assert_code(self, raw, code, config=None):
        with self.assertRaises(InvalidModelSpecError) as raised:
            self.parse(raw, config)
        self.assertIs(type(raised.exception), InvalidModelSpecError)
        self.assertEqual([d.code for d in raised.exception.diagnostics], ['kimi.' + code])
        return raised.exception

    def assert_diagnostics(self, diagnostics, codes, severity):
        self.assertIs(type(diagnostics), tuple)
        self.assertEqual([d.code for d in diagnostics], codes)
        for diagnostic in diagnostics:
            self.assertIs(type(diagnostic), Diagnostic)
            self.assertIs(type(diagnostic.message), str)
            self.assertTrue(diagnostic.message.strip())
            self.assertEqual(diagnostic.message, MESSAGES[diagnostic.code])
            self.assertEqual(diagnostic.severity, severity)
            self.assertIsNone(diagnostic.start)
            self.assertIsNone(diagnostic.end)

    def test_public_plugin_identity_versions_and_required_call_shape(self):
        checked = validate_plugin_module(kimi, provider_id='kimi')
        self.assertEqual(checked, validate_plugin(kimi.plugin, provider_id='kimi'))
        self.assertEqual(checked.identity.api_version, PROFILE['provider_api_version'])
        self.assertEqual(checked.identity.provider_id, 'kimi')
        self.assertEqual(checked.identity.plugin_version, '1.0.0')
        self.assertEqual(checked.identity.description_schema, PROFILE['description_schema'])
        self.assertEqual(kimi.plugin.grammar_version, PROFILE['grammar_version'])
        self.assertEqual(kimi.plugin.capability_revision, PROFILE['capability_revision'])
        with self.assertRaises(TypeError):
            kimi.plugin.parse_model_spec('kimi-k3')
        with self.assertRaises(TypeError):
            kimi.plugin.parse_model_spec('kimi-k3', {})

    def test_every_positive_corpus_full_description_and_ordered_warning(self):
        self.assertEqual(len(CASES), 378)
        self.assertEqual(sum(case['accepted'] for case in CASES), 115)
        for case in CASES:
            if not case['accepted']:
                continue
            with self.subTest(case=case['id']):
                result = self.parse(case['raw_spec'], case['config'])
                self.assertIs(type(result), ModelSpecResult)
                self.assertEqual(result.description, case['expected']['description'])
                self.assert_diagnostics(result.diagnostics, case['expected']['diagnostic_codes'], 'warning')
                validate_description(result.description)
                self.assertEqual(json.loads(json.dumps(result.description, allow_nan=False)), result.description)

    def test_every_negative_corpus_exact_error_kind_code_and_diagnostic(self):
        self.assertEqual(sum(not case['accepted'] for case in CASES), 263)
        for case in CASES:
            if case['accepted']:
                continue
            with self.subTest(case=case['id']):
                error_type = (InvalidModelSpecError if case['expected']['error_kind'] == 'model_spec'
                              else InvalidProviderConfigError)
                with self.assertRaises(error_type) as raised:
                    kimi.plugin.parse_model_spec(case['raw_spec'], config=case['config'])
                self.assertIs(type(raised.exception), error_type)
                self.assert_diagnostics(raised.exception.diagnostics, [case['expected']['code']], 'error')
                self.assertFalse(hasattr(raised.exception, 'description'))

    def test_every_declared_diagnostic_code_has_independent_corpus_and_message_coverage(self):
        model_codes = {case['expected']['code'] for case in CASES if not case['accepted']
                       and case['expected']['error_kind'] == 'model_spec'}
        config_codes = {case['expected']['code'] for case in CASES if not case['accepted']
                        and case['expected']['error_kind'] == 'provider_config'}
        warning_codes = {code for case in CASES if case['accepted']
                         for code in case['expected']['diagnostic_codes']}
        self.assertEqual(model_codes, set(PROFILE['model_error_codes']))
        self.assertEqual(config_codes, set(PROFILE['config_error_codes']))
        self.assertEqual(warning_codes, set(PROFILE['warning_codes']))
        self.assertEqual(set(MESSAGES), model_codes | config_codes | warning_codes)
        self.assertTrue(all(type(message) is str and message.strip() for message in MESSAGES.values()))

    def test_success_corpus_crosses_strict_detached_public_result_boundary(self):
        identity = validate_plugin(kimi.plugin, provider_id='kimi').identity
        for case in CASES:
            if not case['accepted']:
                continue
            with self.subTest(case=case['id']):
                result = self.parse(case['raw_spec'], case['config'])
                resolution = result_from_plugin({'provider': 'kimi', 'spec': case['raw_spec']}, identity, result)
                self.assertEqual((resolution.status, resolution.reason), ('valid', None))
                result.description.clear()
                self.assertEqual(resolution.description, case['expected']['description'])
                self.assertEqual(resolution.model_override, {'provider': 'kimi', 'spec': case['raw_spec']})

    def test_negative_corpus_retains_configuration_vs_spec_public_outcomes(self):
        identity = validate_plugin(kimi.plugin, provider_id='kimi').identity
        for case in CASES:
            if case['accepted'] or not case['native_input_valid']:
                continue
            with self.subTest(case=case['id']):
                model_error = case['expected']['error_kind'] == 'model_spec'
                error_type = InvalidModelSpecError if model_error else InvalidProviderConfigError
                with self.assertRaises(error_type) as raised:
                    kimi.plugin.parse_model_spec(case['raw_spec'], config=case['config'])
                resolution = result_from_exception({'provider': 'kimi', 'spec': case['raw_spec']},
                                                   identity, raised.exception)
                reason = 'invalid_model_spec' if model_error else 'invalid_provider_config'
                self.assertEqual((resolution.status, resolution.reason),
                                 ('invalid' if model_error else 'plugin_error', reason))
                self.assertEqual([d.code for d in resolution.diagnostics], [reason, case['expected']['code']])
                self.assertIsNone(resolution.description)

    def test_config_is_explicit_checked_first_and_never_mutated(self):
        for raw in (None, 'bad!', '\0', ' ', 'x' * 17000):
            with self.subTest(raw_type=type(raw)), self.assertRaises(InvalidProviderConfigError) as raised:
                kimi.plugin.parse_model_spec(raw, config={'unknown_model_policy': 'invalid'})
            self.assertEqual([d.code for d in raised.exception.diagnostics], ['kimi.config_value'])
        config = {'unknown_model_policy': 'warn'}
        before = deepcopy(config)
        self.parse(config=MappingProxyType(config))
        self.assertEqual(config, before)
        for bad, code in ((None, 'config_type'), ([], 'config_type'), ('warn', 'config_type'),
                          (1, 'config_type'), ({1: 'warn'}, 'unknown_config'),
                          ({'model': 'kimi-k3'}, 'unknown_config'),
                          ({'unknown_model_policy': None}, 'config_value')):
            with self.subTest(config=bad), self.assertRaises(InvalidProviderConfigError) as raised:
                kimi.plugin.parse_model_spec('kimi-k3', config=bad)
            self.assertEqual([d.code for d in raised.exception.diagnostics], ['kimi.' + code])

    def test_subclass_values_are_not_coerced_to_exact_strings(self):
        class Text(str):
            pass
        self.assert_code(Text('kimi-k3'), 'spec_type')
        for bad, code in (({Text('unknown_model_policy'): 'warn'}, 'unknown_config'),
                          ({'unknown_model_policy': Text('warn')}, 'config_value')):
            with self.subTest(config=bad), self.assertRaises(InvalidProviderConfigError) as raised:
                kimi.plugin.parse_model_spec('kimi-k3', config=bad)
            self.assertEqual([d.code for d in raised.exception.diagnostics], ['kimi.' + code])

    def test_syntax_examples_and_detached_declared_configuration(self):
        help_text = kimi.plugin.syntax_help
        self.assertIs(type(help_text), str)
        for word in ('model', 'surface', 'reasoning_effort', 'thinking', 'keep',
                     'unknown_model_policy', 'responses', 'chat-completions', 'offline'):
            self.assertIn(word, help_text)
        forms = set()
        self.assertGreaterEqual(len(kimi.plugin.examples), 2)
        for raw in kimi.plugin.examples:
            result = self.parse(raw)
            validate_description(result.description)
            self.assertEqual(result.description['raw_spec'], raw)
            forms.add(result.description['form'])
        self.assertEqual(forms, {'bare', 'object'})
        schema = kimi.plugin.configuration_schema
        self.assertEqual(set(schema['properties']), {'unknown_model_policy'})
        self.assertEqual(schema['properties']['unknown_model_policy']['enum'], ['warn', 'reject'])
        self.assertFalse(schema['additionalProperties'])
        schema['properties'].clear()
        self.assertIn('unknown_model_policy', kimi.plugin.configuration_schema['properties'])

    def test_package_data_exact_bounded_revision_declared_for_capture_and_packaging(self):
        directory = Path(kimi.__file__).parent / 'kimi_data'
        names = ('capabilities.json', 'description-schema.json', 'sources.json')
        for name in names:
            self.assertEqual((directory / name).read_bytes(), (FIXTURES / name).read_bytes())
        raw = (directory / 'capabilities.json').read_bytes()
        self.assertLessEqual(len(raw), kimi.CAPABILITY_MAX_BYTES)
        self.assertEqual(hashlib.sha256(raw).hexdigest(), kimi.CAPABILITY_SHA256)
        self.assertEqual(kimi.CAPABILITY_REVISION, KNOWLEDGE['revision'])
        self.assertEqual(set(kimi._KNOWLEDGE['models']), set(KNOWLEDGE['models']))
        declaration = json.loads((directory.parent / 'kimi.provider.json').read_text(encoding='utf-8'))
        self.assertEqual(declaration, {'schema_version': 1, 'files': ['kimi_data/' + name for name in names]})
        import tomllib
        package = tomllib.loads((ROOT / 'pyproject.toml').read_text())['tool']['setuptools']['package-data']
        self.assertIn('kimi_data/*.json', package['queuetie.provider_plugins'])

    def test_corrupt_oversized_or_missing_capabilities_are_plugin_defects(self):
        loader = kimi.__spec__.loader
        for raw in (b'{}', b'bad', b' ' * (kimi.CAPABILITY_MAX_BYTES + 1), 'not bytes'):
            with self.subTest(raw_type=type(raw)), patch.object(loader, 'get_data', return_value=raw):
                with self.assertRaises(RuntimeError):
                    kimi._load_capabilities()
        with patch.object(loader, 'get_data', side_effect=FileNotFoundError):
            with self.assertRaises(FileNotFoundError):
                kimi._load_capabilities()

    def test_capability_restrictions_and_defaults_are_transitively_immutable(self):
        with self.assertRaises(TypeError):
            kimi._KNOWLEDGE['models']['new-model'] = {}
        row = kimi._KNOWLEDGE['models']['kimi-k3']
        with self.assertRaises(TypeError):
            row['surface_profiles']['messages'] = 'k3-chat'
        profile = kimi._KNOWLEDGE['profiles']['k3-chat']
        with self.assertRaises(TypeError):
            profile['effort_values'][0] = 'none'
        with self.assertRaises(TypeError):
            profile['documented_defaults']['reasoning_effort']['value'] = 'none'
        with self.assertRaises(TypeError):
            row['source_ids'][0] = 'invented'

    def test_mutating_nested_result_never_changes_later_results(self):
        raw = spec('kimi-k2.6', surface='chat-completions', thinking={'type':'disabled', 'keep':'all'})
        first = self.parse(raw)
        second = self.parse(raw)
        first.description['requested']['thinking']['type'] = 'enabled'
        first.description['documented_defaults']['thinking.type']['value'] = 'disabled'
        first.description['capability_check']['documented_options'].clear()
        first.description['capability_check']['unverified_options'].clear()
        first.description['capability_check']['uncertainties'].clear()
        first.description['omitted'].clear()
        first.description['omitted_paths'].clear()
        self.assertEqual(self.parse(raw), second)

    def test_all_positive_results_deterministic_across_repetitions_and_instances(self):
        other = kimi.KimiProvider()
        for case in CASES:
            if not case['accepted']:
                continue
            with self.subTest(case=case['id']):
                first = self.parse(case['raw_spec'], case['config'])
                second = other.parse_model_spec(case['raw_spec'], config=case['config'])
                self.assertEqual(json.dumps(first.description, sort_keys=True, allow_nan=False),
                                 json.dumps(second.description, sort_keys=True, allow_nan=False))
                self.assertEqual(first.diagnostics, second.diagnostics)

    def test_structured_requests_decode_once_and_bare_names_never_decode(self):
        raw = spec(surface='chat-completions', reasoning_effort='high')
        with patch.object(kimi.json, 'loads', wraps=json.loads) as loads:
            self.parse(raw)
            self.assertEqual(loads.call_count, 1)
        with patch.object(kimi.json, 'loads', wraps=json.loads) as loads:
            self.assert_code(spec('kimi-k2.6', surface='chat-completions', reasoning_effort='max'), 'unsupported_effort')
            self.assertEqual(loads.call_count, 1)
        with patch.object(kimi.json, 'loads', side_effect=AssertionError('unexpected JSON parse')):
            self.parse('kimi-k3')

    def test_full_corpus_interpretation_never_reads_ambient_files_environment_or_services(self):
        forbidden = AssertionError('ambient operation denied')
        with ExitStack() as stack:
            for owner, name in ((io, 'open'), (os, 'open'), (os, 'getenv'),
                                (type(os.environ), '__getitem__'), (type(os.environ), '__iter__'),
                                (type(os.environ), '__contains__'), (os.environ, 'get'),
                                (Path, 'home'), (socket, 'socket'), (socket, 'getaddrinfo'),
                                (subprocess, 'Popen'), (os, 'system')):
                stack.enter_context(patch.object(owner, name, side_effect=forbidden))
            stack.enter_context(patch('builtins.open', side_effect=forbidden))
            # Controls prove the active guards reject the operations being denied.
            for operation in (lambda: open('synthetic-kimi-client-config'),
                              lambda: os.getenv('MOONSHOT_API_KEY'),
                              lambda: os.environ.get('KIMI_MODEL'),
                              lambda: socket.socket(),
                              lambda: subprocess.Popen(['kimi', '--version'])):
                with self.assertRaisesRegex(AssertionError, 'ambient operation denied'):
                    operation()
            for case in CASES:
                if case['accepted']:
                    self.assertEqual(self.parse(case['raw_spec'], case['config']).description,
                                     case['expected']['description'])
                else:
                    error = (InvalidModelSpecError if case['expected']['error_kind'] == 'model_spec'
                             else InvalidProviderConfigError)
                    with self.assertRaises(error):
                        kimi.plugin.parse_model_spec(case['raw_spec'], config=case['config'])

    def test_only_stdlib_and_public_api_imports_without_test_or_vendor_dependency(self):
        tree = ast.parse(Path(kimi.__file__).read_text(encoding='utf-8'))
        imports = {node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)}
        imports |= {alias.name for node in ast.walk(tree) if isinstance(node, ast.Import) for alias in node.names}
        for name in imports:
            self.assertTrue(name == 'queuetie.provider_api' or name.split('.')[0] in sys.stdlib_module_names, name)
        initializer = ast.parse((Path(kimi.__file__).parent / '__init__.py').read_text(encoding='utf-8'))
        self.assertFalse(any(isinstance(node, (ast.Import, ast.ImportFrom)) for node in ast.walk(initializer)))

    def test_unexpected_failures_and_interrupts_never_become_spec_errors(self):
        for error in (RuntimeError('defect'), TypeError('defect'), KeyboardInterrupt(), SystemExit(3)):
            with self.subTest(error=type(error)), patch.object(kimi, '_parse', side_effect=error):
                with self.assertRaises(type(error)):
                    self.parse()

    def test_raw_whitespace_escapes_and_fixed_control_path_order_preserved(self):
        raw = (' \r\n{"thinking":{"keep":null},"surface":"chat-completions",'
               '"mo\\u0064el":"kimi-k2.6"}\t')
        description = self.parse(raw).description
        self.assertEqual(description['raw_spec'], raw)
        self.assertEqual(list(description['requested']), ['model', 'surface', 'thinking'])
        self.assertEqual(description['requested']['thinking'], {'keep': None})
        self.assertEqual(description['omitted'], ['reasoning_effort'])
        self.assertEqual(description['omitted_paths'], ['reasoning_effort', 'thinking.type'])
        self.assertEqual(description['capability_check']['documented_options'], ['surface', 'thinking.keep'])
        self.assertEqual(description['capability_check']['unverified_options'], [])

    def test_omission_null_and_explicit_defaults_never_become_effective_values(self):
        bare = self.parse().description
        omitted = self.parse(spec(surface='chat-completions')).description
        explicit = self.parse(spec(surface='chat-completions', reasoning_effort='max')).description
        self.assertEqual(bare['requested'], {'model': 'kimi-k3'})
        self.assertEqual(bare['omitted'], list(OPTION_ORDER))
        self.assertEqual(bare['omitted_paths'], list(CONTROL_ORDER))
        self.assertEqual(bare['documented_defaults'], {})
        self.assertNotIn('reasoning_effort', omitted['requested'])
        self.assertEqual(explicit['requested']['reasoning_effort'], 'max')
        self.assertEqual(omitted['documented_defaults'], explicit['documented_defaults'])
        self.assertEqual(omitted['documented_defaults']['reasoning_effort'], {
            'value': 'max', 'scope': 'chat-completions', 'source': 'kimi-effort',
        })
        keep = self.parse(spec('kimi-k2.6', surface='chat-completions', thinking={'keep': None})).description
        self.assertEqual(keep['requested']['thinking'], {'keep': None})
        self.assertIn('thinking.type', keep['omitted_paths'])
        self.assertNotIn('thinking.keep', keep['omitted_paths'])
        for description in (bare, omitted, explicit, keep):
            for flag in ('service_verified', 'effective_defaults_resolved', 'alias_resolved'):
                self.assertIs(description['capability_check'][flag], False)

    def test_symbolic_names_under_reject_policy_keep_unverified_requested_controls(self):
        for model, row in KNOWLEDGE['models'].items():
            if not row['symbolic']:
                continue
            for surface in ('code-chat-completions', 'code-messages'):
                with self.subTest(model=model, surface=surface):
                    raw = spec(model, surface=surface, reasoning_effort='max',
                               thinking={'type':'disabled', 'keep':None})
                    result = self.parse(raw, {'unknown_model_policy':'reject'})
                    self.assertEqual(result.description['requested'], json.loads(raw))
                    self.assertEqual(result.description['documented_defaults'], {})
                    self.assertEqual(result.description['capability_check']['documented_options'], ['surface'])
                    self.assertEqual(result.description['capability_check']['unverified_options'],
                                     ['reasoning_effort', 'thinking.type', 'thinking.keep'])
                    self.assertEqual([d.code for d in result.diagnostics],
                                     ['kimi.symbolic_model', 'kimi.unverified_capabilities'])

    def test_unknowns_never_borrow_capabilities_or_rewrite_requested_controls(self):
        for model in ('KIMI-K3', 'kimi-k3-latest', 'kimi-k3-20991231', 'kimi-k2-thinking', 'kimi-future-2099'):
            with self.subTest(model=model):
                raw = spec(model, surface='chat-completions', reasoning_effort='max',
                           thinking={'type':'disabled', 'keep':None})
                result = self.parse(raw)
                self.assertEqual(result.description['requested'], json.loads(raw))
                self.assertEqual(result.description['documented_defaults'], {})
                self.assertEqual(result.description['capability_check']['model_status'], 'unknown')
                self.assertEqual(result.description['capability_check']['documented_options'], [])
                self.assertEqual(result.description['capability_check']['unverified_options'], list(CONTROL_ORDER))
                self.assertEqual([d.code for d in result.diagnostics],
                                 ['kimi.unknown_model', 'kimi.unverified_capabilities'])
                self.assert_code(raw, 'unknown_model', {'unknown_model_policy':'reject'})

    def test_known_exclusions_reject_under_both_policies_without_coercion(self):
        for policy in ('warn', 'reject'):
            config = {'unknown_model_policy':policy}
            for model in ('kimi-k2.6', 'kimi-k2.7-code', 'kimi-k2.7-code-highspeed'):
                self.assert_code(spec(model, surface='responses'), 'unsupported_surface', config)
                for effort in ('low', 'high', 'max'):
                    self.assert_code(spec(model, surface='chat-completions', reasoning_effort=effort),
                                     'unsupported_effort', config)
            for thinking in ({'type':'enabled'}, {'keep':None}, {'type':'enabled', 'keep':'all'}):
                self.assert_code(spec(surface='chat-completions', thinking=thinking),
                                 'unsupported_thinking', config)
            for model in ('kimi-k2.7-code', 'kimi-k2.7-code-highspeed'):
                self.assert_code(spec(model, surface='chat-completions', thinking={'type':'disabled'}),
                                 'unsupported_thinking', config)
                self.assert_code(spec(model, surface='chat-completions', thinking={'keep':None}),
                                 'unsupported_keep', config)

    def test_conflicting_partial_objects_and_unverified_combinations_remain_visible(self):
        for model in ('kimi-k2.7-code', 'kimi-k2.7-code-highspeed'):
            for thinking in ({'type':'enabled'}, {'keep':'all'}):
                raw = spec(model, surface='chat-completions', thinking=thinking)
                result = self.parse(raw)
                check = result.description['capability_check']
                self.assertEqual(result.description['requested']['thinking'], thinking)
                self.assertEqual(check['documented_options'], ['surface'])
                self.assertEqual(check['unverified_options'], ['thinking.' + key for key in thinking])
                self.assertEqual(check['uncertainties'], ['partial-k27-thinking-documentation-conflict'])
                self.assertEqual([d.code for d in result.diagnostics],
                                 ['kimi.conflicting_documentation', 'kimi.unverified_capabilities'])
            result = self.parse(spec(model, surface='chat-completions',
                                     thinking={'type':'enabled', 'keep':'all'}))
            self.assertEqual(result.diagnostics, ())
            self.assertEqual(result.description['capability_check']['unverified_options'], [])
        result = self.parse(spec('kimi-k2.6', surface='chat-completions',
                                 thinking={'type':'disabled', 'keep':'all'}))
        self.assertEqual(result.description['capability_check']['uncertainties'],
                         ['k26-disabled-with-preserved-history-unverified'])
        self.assertEqual(result.description['capability_check']['unverified_options'],
                         ['thinking.type', 'thinking.keep'])
        self.assertEqual([d.code for d in result.diagnostics],
                         ['kimi.unverified_combination', 'kimi.unverified_capabilities'])

    def test_profiles_and_defaults_do_not_leak_to_other_surfaces(self):
        for surface in ('responses', 'messages', 'code-chat-completions', 'code-messages'):
            raw = spec(surface=surface, thinking={'type':'disabled', 'keep':None})
            result = self.parse(raw)
            self.assertEqual(result.description['requested'], json.loads(raw))
            self.assertEqual(result.description['documented_defaults'], {})
            self.assertEqual(result.description['capability_check']['unverified_options'][-2:],
                             ['thinking.type', 'thinking.keep'])
        raw = spec('kimi-k2.6', surface='messages', reasoning_effort='max')
        result = self.parse(raw)
        self.assertEqual(result.description['requested'], json.loads(raw))
        self.assertEqual(result.description['capability_check']['documented_options'], [])
        self.assertEqual(result.description['capability_check']['uncertainties'],
                         ['messages-model-list-and-integration-differ'])
        self.assertEqual([d.code for d in result.diagnostics],
                         ['kimi.conflicting_documentation', 'kimi.unverified_capabilities'])

    def test_integer_rejections_are_independent_of_ambient_python_digit_limit(self):
        before = sys.get_int_max_str_digits()
        self.addCleanup(sys.set_int_max_str_digits, before)
        for limit in (640, 0):
            sys.set_int_max_str_digits(limit)
            for token in ('1.0', '1e0', 'true', 'null', '0', '9' * 8000, '-' + '9' * 8000):
                raw = '{"model":"kimi-k3","surface":"chat-completions","reasoning_effort":' + token + '}'
                self.assert_code(raw, 'option_type')
            self.assert_code('9' * 8000, 'object_required')
            self.assert_code('{"model":"kimi-k3","extra":1e9999}', 'invalid_json')

    def test_utf8_bound_depth_precedence_and_quoted_brackets(self):
        model = 'kimi-k3'
        raw = ' ' * (16384 - len(model)) + model
        self.assertEqual(self.parse(raw).description['raw_spec'], raw)
        self.assert_code(raw + '\t', 'spec_too_large')
        self.assert_code('\u00a0' * 8193, 'spec_too_large')
        self.assert_code('x' * 16384 + '\0', 'spec_unicode')
        for depth, code in ((15, 'unknown_option'), (16, 'invalid_json')):
            self.assert_code('{"model":"kimi-k3","unused":' + '[' * depth + '0' + ']' * depth + '}', code)
        self.assert_code(spec(unused='"\\' + '[' * 32 + '}' * 32), 'unknown_option')

    def test_diagnostics_do_not_echo_excluded_values_or_invalid_configuration(self):
        marker = 'synthetic-do-not-echo-value'
        error = self.assert_code(spec(api_key=marker), 'unknown_option')
        self.assertNotIn(marker, str(error))
        self.assertNotIn(marker, json.dumps([d.message for d in error.diagnostics]))
        with self.assertRaises(InvalidProviderConfigError) as raised:
            self.parse(config={'unknown_model_policy':marker})
        self.assertNotIn(marker, str(raised.exception))
        self.assertNotIn(marker, json.dumps([d.message for d in raised.exception.diagnostics]))


if __name__ == '__main__':
    unittest.main()
