"""21.02 runtime checks against the independent, unchanged 21.01 corpus.

The public provider is the implementation under test. Literal expected results
come from the frozen corpus; the test-only interpreter is used solely for closed
description validation. Worker/discovery/conformance execution is covered by
test_deepseek_provider_integration.py, not simulated in these unit tests.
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

from deepseek_grammar_contract import (
    CONTROL_ORDER, FIXTURES, KNOWLEDGE, OPTION_ORDER, PROFILE,
    validate_description,
)
from queuetie.provider_api import (
    Diagnostic, InvalidModelSpecError, InvalidProviderConfigError, ModelSpecResult,
)
from queuetie.provider_contract import validate_plugin, validate_plugin_module
from queuetie.provider_results import result_from_exception, result_from_plugin
from queuetie.provider_plugins import deepseek


ROOT = Path(__file__).resolve().parents[1]
CASES = json.loads((FIXTURES / 'cases.json').read_text(encoding='utf-8'))['cases']


def spec(model='deepseek-flash', **options):
    return json.dumps({'model': model, **options}, ensure_ascii=True, separators=(',', ':'))


class DeepSeekProviderTests(unittest.TestCase):
    def parse(self, raw='deepseek-flash', config=None):
        return deepseek.plugin.parse_model_spec(raw, config={} if config is None else config)

    def assert_code(self, raw, code, config=None):
        with self.assertRaises(InvalidModelSpecError) as raised:
            self.parse(raw, config)
        self.assertIs(type(raised.exception), InvalidModelSpecError)
        self.assert_diagnostics(raised.exception.diagnostics, ['deepseek.' + code], 'error')
        return raised.exception

    def assert_diagnostics(self, diagnostics, codes, severity):
        self.assertIs(type(diagnostics), tuple)
        self.assertEqual([diagnostic.code for diagnostic in diagnostics], codes)
        self.assertEqual(len(codes), len(set(codes)))
        for diagnostic in diagnostics:
            self.assertIs(type(diagnostic), Diagnostic)
            self.assertIs(type(diagnostic.message), str)
            self.assertTrue(diagnostic.message.strip())
            self.assertEqual(diagnostic.severity, severity)
            self.assertIsNone(diagnostic.start)
            self.assertIsNone(diagnostic.end)

    def test_public_plugin_identity_versions_and_required_call_shape(self):
        checked = validate_plugin_module(deepseek, provider_id='deepseek')
        self.assertEqual(checked, validate_plugin(deepseek.plugin, provider_id='deepseek'))
        self.assertEqual(checked.identity.api_version, PROFILE['provider_api_version'])
        self.assertEqual(checked.identity.provider_id, 'deepseek')
        self.assertEqual(checked.identity.plugin_version, '1.0.0')
        self.assertEqual(checked.identity.description_schema, PROFILE['description_schema'])
        self.assertEqual(deepseek.plugin.grammar_version, PROFILE['grammar_version'])
        self.assertEqual(deepseek.plugin.capability_revision, PROFILE['capability_revision'])
        with self.assertRaises(TypeError):
            deepseek.plugin.parse_model_spec('deepseek-flash')
        with self.assertRaises(TypeError):
            deepseek.plugin.parse_model_spec('deepseek-flash', {})

    def test_every_positive_corpus_full_description_and_ordered_warning(self):
        self.assertEqual(len(CASES), 396)
        self.assertEqual(sum(case['accepted'] for case in CASES), 143)
        for case in CASES:
            if not case['accepted']:
                continue
            with self.subTest(case=case['id']):
                result = self.parse(case['raw_spec'], case['config'])
                self.assertIs(type(result), ModelSpecResult)
                self.assertEqual(result.description, case['expected']['description'])
                self.assert_diagnostics(result.diagnostics, case['expected']['diagnostic_codes'], 'warning')
                self.assertEqual(result.description['raw_spec'], case['raw_spec'])
                validate_description(result.description)
                self.assertEqual(json.loads(json.dumps(result.description, allow_nan=False)),
                                 result.description)

    def test_every_negative_corpus_exact_error_kind_and_diagnostic_code(self):
        self.assertEqual(sum(not case['accepted'] for case in CASES), 253)
        for case in CASES:
            if case['accepted']:
                continue
            with self.subTest(case=case['id']):
                error_type = (InvalidModelSpecError if case['expected']['error_kind'] == 'model_spec'
                              else InvalidProviderConfigError)
                with self.assertRaises(error_type) as raised:
                    deepseek.plugin.parse_model_spec(case['raw_spec'], config=case['config'])
                self.assertIs(type(raised.exception), error_type)
                self.assert_diagnostics(raised.exception.diagnostics, [case['expected']['code']], 'error')
                self.assertFalse(hasattr(raised.exception, 'description'))

    def test_declared_codes_and_uncertainties_have_literal_corpus_coverage(self):
        for kind, key in (('model_spec', 'model_error_codes'), ('provider_config', 'config_error_codes')):
            self.assertEqual({case['expected']['code'] for case in CASES if not case['accepted']
                              and case['expected']['error_kind'] == kind}, set(PROFILE[key]))
        self.assertEqual({code for case in CASES if case['accepted']
                          for code in case['expected']['diagnostic_codes']}, set(PROFILE['warning_codes']))
        self.assertEqual({item for case in CASES if case['accepted']
                          for item in case['expected']['description']['capability_check']['uncertainties']},
                         set(PROFILE['uncertainty_ids']))

    def test_success_corpus_crosses_strict_detached_public_result_boundary(self):
        identity = validate_plugin(deepseek.plugin, provider_id='deepseek').identity
        for case in CASES:
            if not case['accepted']:
                continue
            with self.subTest(case=case['id']):
                result = self.parse(case['raw_spec'], case['config'])
                resolution = result_from_plugin({'provider': 'deepseek', 'spec': case['raw_spec']},
                                                identity, result)
                self.assertEqual((resolution.status, resolution.reason), ('valid', None))
                result.description.clear()
                self.assertEqual(resolution.description, case['expected']['description'])
                self.assertEqual(resolution.model_override, {'provider': 'deepseek', 'spec': case['raw_spec']})

    def test_negative_corpus_retains_config_vs_spec_public_outcomes(self):
        identity = validate_plugin(deepseek.plugin, provider_id='deepseek').identity
        for case in CASES:
            if case['accepted'] or not case['native_input_valid']:
                continue
            with self.subTest(case=case['id']):
                model_error = case['expected']['error_kind'] == 'model_spec'
                error_type = InvalidModelSpecError if model_error else InvalidProviderConfigError
                with self.assertRaises(error_type) as raised:
                    deepseek.plugin.parse_model_spec(case['raw_spec'], config=case['config'])
                resolution = result_from_exception({'provider': 'deepseek', 'spec': case['raw_spec']},
                                                   identity, raised.exception)
                reason = 'invalid_model_spec' if model_error else 'invalid_provider_config'
                self.assertEqual((resolution.status, resolution.reason),
                                 ('invalid' if model_error else 'plugin_error', reason))
                self.assertEqual([d.code for d in resolution.diagnostics], [reason, case['expected']['code']])
                self.assertIsNone(resolution.description)

    def test_config_is_explicit_validated_first_and_never_mutated(self):
        for raw in (None, 'bad!', '\0', ' ', 'x' * 17000):
            with self.subTest(raw_type=type(raw)), self.assertRaises(InvalidProviderConfigError) as raised:
                deepseek.plugin.parse_model_spec(raw, config={'unknown_model_policy': 'invalid'})
            self.assert_diagnostics(raised.exception.diagnostics, ['deepseek.config_value'], 'error')
        config = {'unknown_model_policy': 'warn'}
        before = deepcopy(config)
        self.parse(config=MappingProxyType(config))
        self.assertEqual(config, before)
        for bad, code in ((None, 'config_type'), ([], 'config_type'), ('warn', 'config_type'),
                          (1, 'config_type'), ({1: 'warn'}, 'unknown_config'),
                          ({'model': 'deepseek-flash'}, 'unknown_config'),
                          ({'api_key': 'synthetic-unused-value'}, 'unknown_config'),
                          ({'unknown_model_policy': None}, 'config_value')):
            with self.subTest(config=bad), self.assertRaises(InvalidProviderConfigError) as raised:
                deepseek.plugin.parse_model_spec('deepseek-flash', config=bad)
            self.assert_diagnostics(raised.exception.diagnostics, ['deepseek.' + code], 'error')

    def test_subclass_values_are_not_coerced_to_exact_strings(self):
        class Text(str):
            pass

        self.assert_code(Text('deepseek-flash'), 'spec_type')
        for bad, code in (({Text('unknown_model_policy'): 'warn'}, 'unknown_config'),
                          ({'unknown_model_policy': Text('warn')}, 'config_value')):
            with self.subTest(config=bad), self.assertRaises(InvalidProviderConfigError) as raised:
                deepseek.plugin.parse_model_spec('deepseek-flash', config=bad)
            self.assert_diagnostics(raised.exception.diagnostics, ['deepseek.' + code], 'error')

    def test_syntax_examples_and_detached_declared_configuration(self):
        help_text = deepseek.plugin.syntax_help
        self.assertIs(type(help_text), str)
        for word in ('model', 'thinking', 'reasoning_effort', 'unknown_model_policy',
                     'chat-completions', 'offline'):
            self.assertIn(word, help_text)
        forms = set()
        self.assertGreaterEqual(len(deepseek.plugin.examples), 2)
        for raw in deepseek.plugin.examples:
            result = self.parse(raw)
            validate_description(result.description)
            self.assertEqual(result.description['raw_spec'], raw)
            forms.add(result.description['form'])
        self.assertEqual(forms, {'bare', 'object'})
        schema = deepseek.plugin.configuration_schema
        self.assertEqual(set(schema['properties']), {'unknown_model_policy'})
        self.assertEqual(schema['properties']['unknown_model_policy']['enum'], ['warn', 'reject'])
        self.assertFalse(schema['additionalProperties'])
        schema['properties'].clear()
        self.assertIn('unknown_model_policy', deepseek.plugin.configuration_schema['properties'])

    def test_package_data_matches_bounded_revision_and_capture_declaration(self):
        directory = Path(deepseek.__file__).parent / 'deepseek_data'
        names = ('capabilities.json', 'description-schema.json', 'sources.json')
        for name in names:
            with self.subTest(resource=name):
                self.assertEqual((directory / name).read_bytes(), (FIXTURES / name).read_bytes())
        raw = (directory / 'capabilities.json').read_bytes()
        self.assertLessEqual(len(raw), deepseek.CAPABILITY_MAX_BYTES)
        self.assertEqual(hashlib.sha256(raw).hexdigest(), deepseek.CAPABILITY_SHA256)
        self.assertEqual(deepseek.CAPABILITY_REVISION, KNOWLEDGE['revision'])
        self.assertEqual(set(deepseek._KNOWLEDGE['models']), set(KNOWLEDGE['models']))
        declaration = json.loads((directory.parent / 'deepseek.provider.json').read_text(encoding='utf-8'))
        self.assertEqual(declaration, {'schema_version': 1, 'files': ['deepseek_data/' + name for name in names]})
        import tomllib
        package = tomllib.loads((ROOT / 'pyproject.toml').read_text(encoding='utf-8'))
        self.assertIn('deepseek_data/*.json', package['tool']['setuptools']['package-data']['queuetie.provider_plugins'])

    def test_corrupt_oversized_missing_and_wrong_revision_resources_are_plugin_defects(self):
        loader = deepseek.__spec__.loader
        for raw in (b'{}', b'not JSON', b' ' * (deepseek.CAPABILITY_MAX_BYTES + 1), 'not bytes'):
            with self.subTest(raw_type=type(raw)), patch.object(loader, 'get_data', return_value=raw):
                with self.assertRaises(RuntimeError):
                    deepseek._load_capabilities()
        with patch.object(loader, 'get_data', side_effect=FileNotFoundError):
            with self.assertRaises(FileNotFoundError):
                deepseek._load_capabilities()
        with patch.object(deepseek, 'CAPABILITY_REVISION', 'unreviewed-test-revision'):
            with self.assertRaises(RuntimeError):
                deepseek._load_capabilities()

    def test_capability_restrictions_aliases_and_defaults_are_transitively_immutable(self):
        with self.assertRaises(TypeError):
            deepseek._KNOWLEDGE['models']['new-model'] = {}
        row = deepseek._KNOWLEDGE['models']['deepseek-v4-flash']
        with self.assertRaises(TypeError):
            row['profile'] = 'invented'
        with self.assertRaises(TypeError):
            row['source_ids'][0] = 'invented'
        profile = deepseek._KNOWLEDGE['profiles']['reviewed-chat']
        with self.assertRaises(TypeError):
            profile['effort_values'][0] = 'invented'
        with self.assertRaises(TypeError):
            profile['effort_aliases']['minimal'] = 'max'
        with self.assertRaises(TypeError):
            profile['documented_defaults']['reasoning_effort']['value'] = 'none'
        with self.assertRaises(TypeError):
            deepseek._KNOWLEDGE['historical_aliases']['deepseek-chat']['current_routing'] = 'known'

    def test_mutating_nested_result_never_changes_later_results(self):
        raw = spec(thinking={'type': 'enabled'}, reasoning_effort='ultra')
        first = self.parse(raw)
        second = self.parse(raw)
        first.description['requested']['thinking']['type'] = 'disabled'
        first.description['documented_defaults']['thinking.type']['value'] = 'disabled'
        first.description['capability_check']['documented_options'].clear()
        first.description['capability_check']['unverified_options'].clear()
        first.description['capability_check']['uncertainties'].clear()
        first.description['omitted'].append('thinking')
        first.description['omitted_paths'].append('thinking.type')
        self.assertEqual(self.parse(raw), second)

    def test_all_positive_results_deterministic_across_repetitions_and_instances(self):
        other = type(deepseek.plugin)()
        for case in CASES:
            if not case['accepted']:
                continue
            with self.subTest(case=case['id']):
                first = self.parse(case['raw_spec'], case['config'])
                second = other.parse_model_spec(case['raw_spec'], config=case['config'])
                self.assertEqual(json.dumps(first.description, allow_nan=False, separators=(',', ':')),
                                 json.dumps(second.description, allow_nan=False, separators=(',', ':')))
                self.assertEqual(first.diagnostics, second.diagnostics)

    def test_structured_requests_decode_once_and_bare_names_never_decode(self):
        raw = spec(thinking={'type': 'enabled'}, reasoning_effort='high')
        with patch.object(deepseek.json, 'loads', wraps=json.loads) as loads:
            self.parse(raw)
            self.assertEqual(loads.call_count, 1)
        invalid = spec(thinking={'type': 'enabled'}, reasoning_effort='none')
        with patch.object(deepseek.json, 'loads', wraps=json.loads) as loads:
            self.assert_code(invalid, 'conflicting_controls')
            self.assertEqual(loads.call_count, 1)
        with patch.object(deepseek.json, 'loads', wraps=json.loads) as loads:
            self.assert_code('{"model":', 'invalid_json')
            self.assertEqual(loads.call_count, 1)
        with patch.object(deepseek.json, 'loads', side_effect=AssertionError('unexpected JSON parse')):
            self.parse('deepseek-flash')
            self.parse('future-2099')

    def test_full_corpus_interpretation_never_reads_ambient_state_or_services(self):
        forbidden = AssertionError('ambient operation denied')
        with ExitStack() as stack:
            for owner, name in ((io, 'open'), (os, 'open'), (os, 'getenv'),
                                (type(os.environ), '__getitem__'), (type(os.environ), '__iter__'),
                                (type(os.environ), '__len__'), (type(os.environ), '__contains__'),
                                (os.environ, 'get'), (Path, 'home'),
                                (socket, 'socket'), (socket, 'getaddrinfo'), (socket, 'create_connection'),
                                (subprocess, 'Popen'), (os, 'system')):
                stack.enter_context(patch.object(owner, name, side_effect=forbidden))
            stack.enter_context(patch('builtins.open', side_effect=forbidden))
            # Positive controls prove that the guards block the operations the
            # provider is forbidden to perform. Values here are synthetic.
            for operation in (lambda: open('synthetic-deepseek-client-config'),
                              lambda: os.getenv('DEEPSEEK_API_KEY'),
                              lambda: os.environ.get('DEEPSEEK_MODEL'),
                              lambda: Path.home(),
                              lambda: socket.create_connection(('invalid.example', 443)),
                              lambda: subprocess.Popen(['deepseek', '--version'])):
                with self.assertRaisesRegex(AssertionError, 'ambient operation denied'):
                    operation()
            for case in CASES:
                with self.subTest(case=case['id']):
                    if case['accepted']:
                        self.assertEqual(self.parse(case['raw_spec'], case['config']).description,
                                         case['expected']['description'])
                    else:
                        error = (InvalidModelSpecError if case['expected']['error_kind'] == 'model_spec'
                                 else InvalidProviderConfigError)
                        with self.assertRaises(error):
                            deepseek.plugin.parse_model_spec(case['raw_spec'], config=case['config'])

    def test_only_stdlib_and_public_api_imports_without_test_or_vendor_dependency(self):
        tree = ast.parse(Path(deepseek.__file__).read_text(encoding='utf-8'))
        imports = {node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)}
        imports |= {alias.name for node in ast.walk(tree) if isinstance(node, ast.Import) for alias in node.names}
        for name in imports:
            self.assertTrue(name == 'queuetie.provider_api' or name.split('.')[0] in sys.stdlib_module_names, name)
        initializer = ast.parse((Path(deepseek.__file__).parent / '__init__.py').read_text(encoding='utf-8'))
        self.assertFalse(any(isinstance(node, (ast.Import, ast.ImportFrom)) for node in ast.walk(initializer)))

    def test_unexpected_failures_and_interrupts_never_become_spec_errors(self):
        for error in (RuntimeError('defect'), TypeError('defect'), ValueError('defect'),
                      KeyboardInterrupt(), SystemExit(3)):
            with self.subTest(error=type(error)), patch.object(deepseek, '_parse', side_effect=error):
                with self.assertRaises(type(error)):
                    self.parse()
        # A decoder/helper defect is distinct from malformed JSON. In
        # particular, a generic ValueError must not become an input rejection.
        defect = ValueError('unexpected decoder failure')
        with patch.object(deepseek.json, 'loads', side_effect=defect):
            with self.assertRaises(ValueError) as caught:
                self.parse(spec())
        self.assertIs(caught.exception, defect)

    def test_raw_whitespace_escapes_and_control_path_order_preserved(self):
        raw = (' \r\n{"reasoning_effort":"high","thinking":{"type":"enabled"},'
               '"mo\\u0064el":"deepseek-\\u0066lash"}\t')
        description = self.parse(raw).description
        self.assertEqual(description['raw_spec'], raw)
        self.assertEqual(list(description['requested']), ['model', 'thinking', 'reasoning_effort'])
        self.assertEqual(description['requested'], {
            'model': 'deepseek-flash', 'thinking': {'type': 'enabled'}, 'reasoning_effort': 'high',
        })
        self.assertEqual(description['omitted'], [])
        self.assertEqual(description['omitted_paths'], [])
        self.assertEqual(description['capability_check']['documented_options'], list(CONTROL_ORDER))
        self.assertEqual(description['capability_check']['unverified_options'], [])

    def test_omission_and_explicit_defaults_never_become_effective_values(self):
        options = ({}, {'thinking': {'type': 'enabled'}}, {'reasoning_effort': 'high'},
                   {'thinking': {'type': 'enabled'}, 'reasoning_effort': 'high'},
                   {'thinking': {'type': 'disabled'}}, {'reasoning_effort': 'none'})
        for explicit in options:
            with self.subTest(explicit=explicit):
                description = self.parse(spec(**explicit)).description
                self.assertEqual(description['requested'], {'model': 'deepseek-flash', **explicit})
                self.assertEqual(description['omitted'], [key for key in OPTION_ORDER if key not in explicit])
                self.assertEqual(description['documented_defaults'],
                                 KNOWLEDGE['profiles']['reviewed-chat']['documented_defaults'])
                for flag in ('service_verified', 'effective_defaults_resolved', 'alias_resolved'):
                    self.assertIs(description['capability_check'][flag], False)
        bare = self.parse().description
        self.assertEqual(bare['requested'], {'model': 'deepseek-flash'})
        self.assertEqual(bare['omitted'], list(OPTION_ORDER))
        self.assertEqual(bare['omitted_paths'], list(CONTROL_ORDER))
        self.assert_code(spec(thinking=None), 'option_type')
        self.assert_code(spec(thinking={}), 'missing_thinking_type')
        self.assert_code(spec(reasoning_effort=None), 'option_type')

    def test_aliases_are_literal_and_guide_only_ultra_stays_unverified(self):
        for model in ('deepseek-v4-flash', 'deepseek-v4-flash-vision-exp'):
            for effort in ('minimal', 'medium', 'xhigh'):
                with self.subTest(model=model, effort=effort):
                    result = self.parse(spec(model, reasoning_effort=effort))
                    self.assertEqual(result.description['requested'], {'model': model, 'reasoning_effort': effort})
                    self.assertEqual(result.description['capability_check']['documented_options'], ['reasoning_effort'])
                    self.assert_diagnostics(result.diagnostics,
                                            ['deepseek.model_alias', 'deepseek.effort_alias'], 'warning')
                    self.assertIs(result.description['capability_check']['alias_resolved'], False)
        for model, row in KNOWLEDGE['models'].items():
            with self.subTest(model=model, effort='ultra'):
                raw = spec(model, thinking={'type': 'enabled'}, reasoning_effort='ultra')
                result = self.parse(raw, {'unknown_model_policy': 'reject'})
                self.assertEqual(result.description['requested'], json.loads(raw))
                check = result.description['capability_check']
                self.assertEqual(check['documented_options'], ['thinking.type'])
                self.assertEqual(check['unverified_options'], ['reasoning_effort'])
                self.assertEqual(check['uncertainties'], ['ultra-absent-from-chat-reference'])
                self.assertIs(check['service_verified'], False)
                model_codes = ['deepseek.model_alias'] if row['identity_kind'] == 'compatibility-alias' else []
                self.assert_diagnostics(result.diagnostics, model_codes + [
                    'deepseek.effort_alias', 'deepseek.documentation_gap', 'deepseek.unverified_capabilities',
                ], 'warning')

    def test_historical_names_never_inherit_current_capabilities_or_defaults(self):
        for model in ('deepseek-chat', 'deepseek-reasoner'):
            with self.subTest(model=model):
                raw = spec(model, thinking={'type': 'enabled'}, reasoning_effort='high')
                result = self.parse(raw)
                self.assertEqual(result.description['requested'], json.loads(raw))
                self.assertEqual(result.description['documented_defaults'], {})
                check = result.description['capability_check']
                self.assertEqual(check['model_status'], 'unknown')
                self.assertEqual(check['identity_kind'], 'historical-alias')
                self.assertEqual(check['documented_options'], [])
                self.assertEqual(check['unverified_options'], list(CONTROL_ORDER))
                self.assertEqual(check['uncertainties'], ['historical-alias-current-routing-unverified'])
                self.assert_diagnostics(result.diagnostics, [
                    'deepseek.historical_alias', 'deepseek.unknown_model', 'deepseek.unverified_capabilities',
                ], 'warning')
                self.assert_code(raw, 'unknown_model', {'unknown_model_policy': 'reject'})

    def test_unknowns_never_borrow_profiles_from_case_prefix_or_marketing_label(self):
        for model in ('DEEPSEEK-FLASH', 'deepseek-flash-latest', 'deepseek-flash-20991231',
                      'DeepSeek-V4.1-Flash', 'deepseek-v4-pro-0813', 'future-2099'):
            with self.subTest(model=model):
                raw = spec(model, thinking={'type': 'enabled'}, reasoning_effort='max')
                result = self.parse(raw)
                self.assertEqual(result.description['requested'], json.loads(raw))
                self.assertEqual(result.description['documented_defaults'], {})
                check = result.description['capability_check']
                self.assertEqual(check['model_status'], 'unknown')
                self.assertEqual(check['identity_kind'], 'unverified')
                self.assertEqual(check['documented_options'], [])
                self.assertEqual(check['unverified_options'], list(CONTROL_ORDER))
                self.assert_diagnostics(result.diagnostics,
                                        ['deepseek.unknown_model', 'deepseek.unverified_capabilities'], 'warning')
                self.assert_code(raw, 'unknown_model', {'unknown_model_policy': 'reject'})

    def test_conflicting_controls_fail_for_known_unknown_and_historical_models(self):
        for model in (*KNOWLEDGE['models'], 'future-2099', 'deepseek-chat'):
            for effort in PROFILE['effort_values']:
                matching = 'disabled' if effort == 'none' else 'enabled'
                opposing = 'enabled' if effort == 'none' else 'disabled'
                with self.subTest(model=model, effort=effort):
                    raw = spec(model, thinking={'type': matching}, reasoning_effort=effort)
                    self.assertEqual(self.parse(raw).description['requested'], json.loads(raw))
                    for policy in ('warn', 'reject'):
                        self.assert_code(spec(model, thinking={'type': opposing}, reasoning_effort=effort),
                                         'conflicting_controls', {'unknown_model_policy': policy})

    def test_excluded_fields_and_typos_reject_even_under_unknown_policy(self):
        for policy in ('warn', 'reject'):
            config = {'unknown_model_policy': policy}
            for model in ('deepseek-flash', 'future-2099'):
                for key in PROFILE['excluded_options']:
                    with self.subTest(policy=policy, model=model, key=key):
                        self.assert_code(spec(model, **{key: 'synthetic-unused-value'}), 'unsupported_option', config)
                self.assert_code(spec(model, thinkng='enabled'), 'unknown_option', config)
                self.assert_code(spec(model, thinking={'type': 'enabled', 'budget_tokens': 10}),
                                 'unknown_option', config)
                self.assert_code(spec(model, surface='responses', surprise=True), 'unknown_option', config)

    def test_integer_rejections_are_independent_of_python_digit_limit(self):
        before = sys.get_int_max_str_digits()
        self.addCleanup(sys.set_int_max_str_digits, before)
        for limit in (640, 0):
            sys.set_int_max_str_digits(limit)
            for token in ('1.0', '1e0', 'true', 'null', '0', '9' * 8000, '-' + '9' * 8000):
                raw = '{"model":"deepseek-flash","reasoning_effort":' + token + '}'
                self.assert_code(raw, 'option_type')
            self.assert_code('9' * 8000, 'object_required')
            self.assert_code('{"model":"deepseek-flash","extra":1e9999}', 'invalid_json')

    def test_utf8_bound_depth_precedence_and_quoted_brackets(self):
        model = 'deepseek-flash'
        raw = ' ' * (16384 - len(model)) + model
        self.assertEqual(self.parse(raw).description['raw_spec'], raw)
        self.assert_code(raw + '\t', 'spec_too_large')
        self.assert_code('\u00a0' * 8193, 'spec_too_large')
        self.assert_code('x' * 16384 + '\0', 'spec_unicode')
        self.assert_code('x' * 16384 + '\ud800', 'spec_unicode')
        for depth, code in ((15, 'unknown_option'), (16, 'invalid_json')):
            self.assert_code('{"model":"deepseek-flash","unused":' + '[' * depth + '0' + ']' * depth + '}', code)
        self.assert_code(spec(unused='"\\' + '[' * 32 + '}' * 32), 'unknown_option')

    def test_reserved_json_roots_and_equivalent_escaped_duplicates(self):
        for token in ('0', '-1', '1e0', 'true', 'false', 'null', '[]', '"deepseek-flash"'):
            self.assert_code(token, 'object_required')
        for token in ('NaN', 'Infinity', '-Infinity', '1e9999'):
            self.assert_code(token, 'invalid_json')
        for model in ('0', 'null', '01'):
            self.assertEqual(self.parse(spec(model)).description['requested']['model'], model)
        self.assertEqual(self.parse('01').description['requested']['model'], '01')
        for raw in ('{"model":"deepseek-flash","mo\\u0064el":"deepseek-flash"}',
                    '{"model":"deepseek-flash","thinking":{"type":"enabled","t\\u0079pe":"enabled"}}',
                    '{"model":"deepseek-flash","extra":{"same":1,"same":1}}'):
            self.assert_code(raw, 'duplicate_option')

    def test_diagnostics_do_not_echo_arbitrary_raw_or_configuration_values(self):
        marker = 'synthetic-do-not-echo-value'
        for raw, code in ((spec(api_key=marker), 'unsupported_option'),
                          (spec(thinking={'type': marker}), 'thinking_value')):
            error = self.assert_code(raw, code)
            self.assertNotIn(marker, str(error))
            self.assertNotIn(marker, json.dumps([d.message for d in error.diagnostics]))
        warning = self.parse(marker)
        self.assertNotIn(marker, json.dumps([d.message for d in warning.diagnostics]))
        with self.assertRaises(InvalidProviderConfigError) as raised:
            self.parse(config={'unknown_model_policy': marker})
        self.assertNotIn(marker, str(raised.exception))
        self.assertNotIn(marker, json.dumps([d.message for d in raised.exception.diagnostics]))


if __name__ == '__main__':
    unittest.main()
