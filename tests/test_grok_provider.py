"""19.02 runtime plugin against the independent, unchanged 19.01 Grok corpus.

Public worker/conformance execution lives in test_grok_provider_integration.py.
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

from grok_grammar_contract import FIXTURES, KNOWLEDGE, OPTION_ORDER, PROFILE, validate_description
from queuetie.provider_api import Diagnostic, InvalidModelSpecError, InvalidProviderConfigError, ModelSpecResult
from queuetie.provider_contract import validate_plugin, validate_plugin_module
from queuetie.provider_results import result_from_exception, result_from_plugin
from queuetie.provider_plugins import grok


ROOT = Path(__file__).resolve().parents[1]
CASES = json.loads((FIXTURES / 'cases.json').read_text(encoding='utf-8'))['cases']
MESSAGES = json.loads((FIXTURES / 'diagnostics-v1.json').read_text(encoding='utf-8'))


def spec(model='grok-4.7', **options):
    return json.dumps({'model': model, **options}, ensure_ascii=True, separators=(',', ':'))


class GrokProviderTests(unittest.TestCase):
    def parse(self, raw='grok-4.7', config=None):
        return grok.plugin.parse_model_spec(raw, config={} if config is None else config)

    def assert_code(self, raw, code, config=None):
        with self.assertRaises(InvalidModelSpecError) as raised:
            self.parse(raw, config)
        self.assertIs(type(raised.exception), InvalidModelSpecError)
        self.assertEqual([d.code for d in raised.exception.diagnostics], ['grok.' + code])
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
        checked = validate_plugin_module(grok, provider_id='grok')
        self.assertEqual(checked, validate_plugin(grok.plugin, provider_id='grok'))
        self.assertEqual(checked.identity.api_version, PROFILE['provider_api_version'])
        self.assertEqual(checked.identity.provider_id, 'grok')
        self.assertEqual(checked.identity.plugin_version, '1.0.0')
        self.assertEqual(checked.identity.description_schema, PROFILE['description_schema'])
        self.assertEqual(grok.plugin.grammar_version, PROFILE['grammar_version'])
        self.assertEqual(grok.plugin.capability_revision, PROFILE['capability_revision'])
        with self.assertRaises(TypeError):
            grok.plugin.parse_model_spec('grok-4.7')
        with self.assertRaises(TypeError):
            grok.plugin.parse_model_spec('grok-4.7', {})

    def test_every_positive_corpus_full_description_and_ordered_warning(self):
        self.assertEqual(len(CASES), 276)
        self.assertEqual(sum(case['accepted'] for case in CASES), 70)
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
        self.assertEqual(sum(not case['accepted'] for case in CASES), 206)
        for case in CASES:
            if case['accepted']:
                continue
            with self.subTest(case=case['id']):
                error_type = (InvalidModelSpecError if case['expected']['error_kind'] == 'model_spec'
                              else InvalidProviderConfigError)
                with self.assertRaises(error_type) as raised:
                    grok.plugin.parse_model_spec(case['raw_spec'], config=case['config'])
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
        identity = validate_plugin(grok.plugin, provider_id='grok').identity
        for case in CASES:
            if not case['accepted']:
                continue
            with self.subTest(case=case['id']):
                result = self.parse(case['raw_spec'], case['config'])
                resolution = result_from_plugin({'provider': 'grok', 'spec': case['raw_spec']}, identity, result)
                self.assertEqual((resolution.status, resolution.reason), ('valid', None))
                result.description.clear()
                self.assertEqual(resolution.description, case['expected']['description'])
                self.assertEqual(resolution.model_override, {'provider': 'grok', 'spec': case['raw_spec']})

    def test_negative_corpus_retains_configuration_vs_spec_public_outcomes(self):
        identity = validate_plugin(grok.plugin, provider_id='grok').identity
        for case in CASES:
            if case['accepted'] or not case['native_input_valid']:
                continue
            with self.subTest(case=case['id']):
                model_error = case['expected']['error_kind'] == 'model_spec'
                error_type = InvalidModelSpecError if model_error else InvalidProviderConfigError
                with self.assertRaises(error_type) as raised:
                    grok.plugin.parse_model_spec(case['raw_spec'], config=case['config'])
                resolution = result_from_exception({'provider': 'grok', 'spec': case['raw_spec']},
                                                   identity, raised.exception)
                reason = 'invalid_model_spec' if model_error else 'invalid_provider_config'
                self.assertEqual((resolution.status, resolution.reason),
                                 ('invalid' if model_error else 'plugin_error', reason))
                self.assertEqual([d.code for d in resolution.diagnostics], [reason, case['expected']['code']])
                self.assertIsNone(resolution.description)

    def test_config_is_explicit_checked_first_and_never_mutated(self):
        for raw in (None, 'bad!', '\0', ' ', 'x' * 17000):
            with self.subTest(raw_type=type(raw)), self.assertRaises(InvalidProviderConfigError) as raised:
                grok.plugin.parse_model_spec(raw, config={'unknown_model_policy': 'invalid'})
            self.assertEqual([d.code for d in raised.exception.diagnostics], ['grok.config_value'])
        config = {'unknown_model_policy': 'warn'}
        before = deepcopy(config)
        self.parse(config=MappingProxyType(config))
        self.assertEqual(config, before)
        for bad, code in ((None, 'config_type'), ([], 'config_type'), ('warn', 'config_type'),
                          (1, 'config_type'), ({1: 'warn'}, 'unknown_config'),
                          ({'model': 'grok-4.7'}, 'unknown_config'),
                          ({'unknown_model_policy': None}, 'config_value')):
            with self.subTest(config=bad), self.assertRaises(InvalidProviderConfigError) as raised:
                grok.plugin.parse_model_spec('grok-4.7', config=bad)
            self.assertEqual([d.code for d in raised.exception.diagnostics], ['grok.' + code])

    def test_subclass_values_are_not_coerced_to_exact_strings(self):
        class Text(str):
            pass
        self.assert_code(Text('grok-4.7'), 'spec_type')
        for bad, code in (({Text('unknown_model_policy'): 'warn'}, 'unknown_config'),
                          ({'unknown_model_policy': Text('warn')}, 'config_value')):
            with self.subTest(config=bad), self.assertRaises(InvalidProviderConfigError) as raised:
                grok.plugin.parse_model_spec('grok-4.7', config=bad)
            self.assertEqual([d.code for d in raised.exception.diagnostics], ['grok.' + code])

    def test_syntax_examples_and_detached_declared_configuration(self):
        help_text = grok.plugin.syntax_help
        self.assertIs(type(help_text), str)
        for word in ('model', 'surface', 'reasoning_effort', 'max_output_tokens', 'max_tokens',
                     'unknown_model_policy', 'responses', 'chat-completions', 'offline'):
            self.assertIn(word, help_text)
        forms = set()
        self.assertGreaterEqual(len(grok.plugin.examples), 2)
        for raw in grok.plugin.examples:
            result = self.parse(raw)
            validate_description(result.description)
            self.assertEqual(result.description['raw_spec'], raw)
            forms.add(result.description['form'])
        self.assertEqual(forms, {'bare', 'object'})
        schema = grok.plugin.configuration_schema
        self.assertEqual(set(schema['properties']), {'unknown_model_policy'})
        self.assertEqual(schema['properties']['unknown_model_policy']['enum'], ['warn', 'reject'])
        self.assertFalse(schema['additionalProperties'])
        schema['properties'].clear()
        self.assertIn('unknown_model_policy', grok.plugin.configuration_schema['properties'])

    def test_package_data_exact_bounded_revision_declared_for_capture_and_packaging(self):
        directory = Path(grok.__file__).parent / 'grok_data'
        names = ('capabilities.json', 'description-schema.json', 'sources.json')
        for name in names:
            self.assertEqual((directory / name).read_bytes(), (FIXTURES / name).read_bytes())
        raw = (directory / 'capabilities.json').read_bytes()
        self.assertLessEqual(len(raw), grok.CAPABILITY_MAX_BYTES)
        self.assertEqual(hashlib.sha256(raw).hexdigest(), grok.CAPABILITY_SHA256)
        self.assertEqual(grok.CAPABILITY_REVISION, KNOWLEDGE['revision'])
        self.assertEqual(set(grok._KNOWLEDGE), set(KNOWLEDGE['models']))
        declaration = json.loads((directory.parent / 'grok.provider.json').read_text(encoding='utf-8'))
        self.assertEqual(declaration, {'schema_version': 1, 'files': ['grok_data/' + name for name in names]})
        import tomllib
        package = tomllib.loads((ROOT / 'pyproject.toml').read_text())['tool']['setuptools']['package-data']
        self.assertIn('grok_data/*.json', package['queuetie.provider_plugins'])

    def test_corrupt_oversized_or_missing_capabilities_are_plugin_defects(self):
        loader = grok.__spec__.loader
        for raw in (b'{}', b'bad', b' ' * (grok.CAPABILITY_MAX_BYTES + 1), 'not bytes'):
            with self.subTest(raw_type=type(raw)), patch.object(loader, 'get_data', return_value=raw):
                with self.assertRaises(RuntimeError):
                    grok._load_capabilities()
        with patch.object(loader, 'get_data', side_effect=FileNotFoundError):
            with self.assertRaises(FileNotFoundError):
                grok._load_capabilities()

    def test_capability_restrictions_and_defaults_are_transitively_immutable(self):
        with self.assertRaises(TypeError):
            grok._KNOWLEDGE['new-model'] = {}
        row = grok._KNOWLEDGE['grok-4.7']
        with self.assertRaises(TypeError):
            row['surfaces']['chat-completions'] = True
        with self.assertRaises(TypeError):
            row['effort_values'][0] = 'none'
        with self.assertRaises(TypeError):
            row['documented_defaults']['reasoning_effort']['value'] = 'none'
        with self.assertRaises(TypeError):
            row['source_ids'][0] = 'invented'

    def test_mutating_nested_result_never_changes_later_results(self):
        raw = spec(surface='responses', reasoning_effort='high', max_output_tokens=512)
        first = self.parse(raw)
        second = self.parse(raw)
        first.description['requested']['reasoning_effort'] = 'low'
        first.description['documented_defaults']['reasoning_effort']['value'] = 'none'
        first.description['capability_check']['documented_options'].clear()
        first.description['capability_check']['unverified_options'].clear()
        first.description['omitted'].clear()
        self.assertEqual(self.parse(raw), second)

    def test_all_positive_results_deterministic_across_repetitions_and_instances(self):
        other = grok.GrokProvider()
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
        raw = spec(surface='responses', reasoning_effort='high', max_output_tokens=512)
        with patch.object(grok.json, 'loads', wraps=json.loads) as loads:
            self.parse(raw)
            self.assertEqual(loads.call_count, 1)
        with patch.object(grok.json, 'loads', wraps=json.loads) as loads:
            self.assert_code(spec('grok-4.5', surface='responses', reasoning_effort='xhigh'), 'unsupported_effort')
            self.assertEqual(loads.call_count, 1)
        with patch.object(grok.json, 'loads', side_effect=AssertionError('unexpected JSON parse')):
            self.parse('grok-4.7')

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
            for operation in (lambda: open('synthetic-grok-client-config'),
                              lambda: os.getenv('XAI_API_KEY'),
                              lambda: os.environ.get('GROK_MODEL'),
                              lambda: socket.socket(),
                              lambda: subprocess.Popen(['grok', '--version'])):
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
                        grok.plugin.parse_model_spec(case['raw_spec'], config=case['config'])

    def test_only_stdlib_and_public_api_imports_without_test_or_vendor_dependency(self):
        tree = ast.parse(Path(grok.__file__).read_text(encoding='utf-8'))
        imports = {node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)}
        imports |= {alias.name for node in ast.walk(tree) if isinstance(node, ast.Import) for alias in node.names}
        for name in imports:
            self.assertTrue(name == 'queuetie.provider_api' or name.split('.')[0] in sys.stdlib_module_names, name)
        initializer = ast.parse((Path(grok.__file__).parent / '__init__.py').read_text(encoding='utf-8'))
        self.assertFalse(any(isinstance(node, (ast.Import, ast.ImportFrom)) for node in ast.walk(initializer)))

    def test_unexpected_failures_and_interrupts_never_become_spec_errors(self):
        for error in (RuntimeError('defect'), TypeError('defect'), KeyboardInterrupt(), SystemExit(3)):
            with self.subTest(error=type(error)), patch.object(grok, '_parse', side_effect=error):
                with self.assertRaises(type(error)):
                    self.parse()

    def test_raw_whitespace_escapes_and_requested_option_order_preserved(self):
        raw = (' \r\n{"max_output_tokens":512,"reasoning_effort":"high",'
               '"surface":"responses","mo\\u0064el":"grok-4.7"}\t')
        description = self.parse(raw).description
        self.assertEqual(description['raw_spec'], raw)
        self.assertEqual(list(description['requested']), ['model', 'surface', 'reasoning_effort', 'max_output_tokens'])
        self.assertEqual(description['omitted'], ['max_tokens'])
        self.assertEqual(description['capability_check']['documented_options'], ['surface', 'reasoning_effort'])
        self.assertEqual(description['capability_check']['unverified_options'], ['max_output_tokens'])

    def test_omission_and_explicit_defaults_are_distinct_and_never_effective_claims(self):
        omitted = self.parse().description
        explicit = self.parse(spec(surface='responses', reasoning_effort='high')).description
        self.assertEqual(omitted['requested'], {'model': 'grok-4.7'})
        self.assertEqual(omitted['omitted'], list(OPTION_ORDER))
        self.assertEqual(explicit['requested']['reasoning_effort'], 'high')
        self.assertEqual(omitted['documented_defaults'], explicit['documented_defaults'])
        for description in (omitted, explicit):
            for flag in ('service_verified', 'effective_defaults_resolved', 'alias_resolved'):
                self.assertIs(description['capability_check'][flag], False)

    def test_symbolic_names_under_reject_policy_keep_all_unverified_requested_controls(self):
        for model, row in KNOWLEDGE['models'].items():
            if not row['symbolic']:
                continue
            with self.subTest(model=model):
                raw = spec(model, surface='chat-completions', reasoning_effort='none', max_tokens=512)
                result = self.parse(raw, {'unknown_model_policy': 'reject'})
                self.assertEqual(result.description['requested'], json.loads(raw))
                self.assertEqual(result.description['documented_defaults'], {})
                self.assertEqual(result.description['capability_check']['documented_options'], [])
                self.assertEqual(result.description['capability_check']['unverified_options'],
                                 ['surface', 'reasoning_effort', 'max_tokens'])
                self.assertEqual(result.description['capability_check']['effort_semantics'], 'unverified')
                self.assertEqual([d.code for d in result.diagnostics],
                                 ['grok.symbolic_model', 'grok.unverified_capabilities'])

    def test_well_formed_unknowns_never_borrow_capabilities_or_change_requested_effort(self):
        for model in ('GROK-4.7', 'grok-4.7-latest', 'grok-4.7-20991231', 'grok-3-mini', 'grok-future-2099'):
            with self.subTest(model=model):
                raw = spec(model, surface='responses', reasoning_effort='none', max_output_tokens=512)
                result = self.parse(raw)
                self.assertEqual(result.description['requested'], json.loads(raw))
                self.assertEqual(result.description['documented_defaults'], {})
                self.assertEqual(result.description['capability_check']['model_status'], 'unknown')
                self.assertEqual(result.description['capability_check']['documented_options'], [])
                self.assertEqual([d.code for d in result.diagnostics],
                                 ['grok.unknown_model', 'grok.unverified_capabilities'])
                self.assert_code(raw, 'unknown_model', {'unknown_model_policy': 'reject'})

    def test_known_exclusions_reject_under_both_policies_without_clamping_or_dropping(self):
        for policy in ('warn', 'reject'):
            config = {'unknown_model_policy': policy}
            self.assert_code(spec('grok-4.5', surface='responses', reasoning_effort='xhigh'),
                             'unsupported_effort', config)
            self.assert_code(spec('grok-4.5', surface='chat-completions', reasoning_effort='xhigh'),
                             'unsupported_effort', config)
            self.assert_code(spec('grok-4.20-multi-agent', surface='chat-completions', reasoning_effort='none'),
                             'unsupported_surface', config)
            for model in ('grok-4.7', 'grok-4.6', 'grok-4.5', 'grok-4.20-multi-agent'):
                self.assert_code(spec(model, surface='responses', reasoning_effort='none'),
                                 'unsupported_effort', config)

    def test_multi_agent_effort_is_agent_count_without_invented_defaults(self):
        for effort in ('low', 'medium', 'high', 'xhigh'):
            result = self.parse(spec('grok-4.20-multi-agent', surface='responses', reasoning_effort=effort))
            self.assertEqual(result.description['requested']['reasoning_effort'], effort)
            self.assertEqual(result.description['capability_check']['effort_semantics'], 'agent-count')
            self.assertEqual(result.description['documented_defaults'], {})
            self.assertEqual(result.diagnostics, ())

    def test_token_bounds_and_integer_lexemes_never_round(self):
        for surface, key in (('responses', 'max_output_tokens'), ('chat-completions', 'max_tokens')):
            for value in (1, 2147483647):
                raw = spec(surface=surface, **{key: value})
                self.assertEqual(self.parse(raw).description['requested'][key], value)
            for token, code in (('1.0', 'option_type'), ('1e0', 'option_type'), ('true', 'option_type'),
                                ('"1"', 'option_type'), ('null', 'option_type'), ('0', 'token_range'),
                                ('2147483648', 'token_range'), ('9' * 8000, 'token_range'),
                                ('-' + '9' * 8000, 'token_range')):
                raw = '{"model":"grok-4.7","surface":"' + surface + '","' + key + '":' + token + '}'
                self.assert_code(raw, code)

    def test_integer_behavior_is_independent_of_ambient_python_digit_limit(self):
        before = sys.get_int_max_str_digits()
        self.addCleanup(sys.set_int_max_str_digits, before)
        for limit in (640, 0):
            sys.set_int_max_str_digits(limit)
            self.test_token_bounds_and_integer_lexemes_never_round()

    def test_utf8_outer_byte_boundary_depth_precedence_and_quoted_brackets(self):
        model = 'grok-4.7'
        raw = ' ' * (16384 - len(model)) + model
        self.assertEqual(self.parse(raw).description['raw_spec'], raw)
        self.assert_code(raw + '\t', 'spec_too_large')
        self.assert_code('\u00a0' * 8193, 'spec_too_large')
        self.assert_code('x' * 16384 + '\0', 'spec_unicode')
        for depth, code in ((15, 'unknown_option'), (16, 'invalid_json')):
            self.assert_code('{"model":"grok-4.7","unused":' + '[' * depth + '0' + ']' * depth + '}', code)
        self.assert_code(spec(unused='"\\' + '[' * 32 + '}' * 32), 'unknown_option')

    def test_diagnostics_do_not_echo_excluded_request_values_or_invalid_configuration(self):
        marker = 'synthetic-do-not-echo-value'
        error = self.assert_code(spec(api_key=marker), 'unknown_option')
        self.assertNotIn(marker, str(error))
        self.assertNotIn(marker, json.dumps([d.message for d in error.diagnostics]))
        with self.assertRaises(InvalidProviderConfigError) as raised:
            self.parse(config={'unknown_model_policy': marker})
        self.assertNotIn(marker, str(raised.exception))
        self.assertNotIn(marker, json.dumps([d.message for d in raised.exception.diagnostics]))
