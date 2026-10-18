"""17.02 production interpreter against independent 17.01 expectations."""
import ast
from collections import Counter
from collections.abc import Mapping
from contextlib import ExitStack
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys
from types import MappingProxyType
import unittest
from unittest.mock import patch

from codex_provider_support import ROOT, FIXTURES, CASES, MESSAGES, SUITES, spec
from codex_grammar_contract import validate_description
from queuetie.provider_api import InvalidModelSpecError, InvalidProviderConfigError, ModelSpecResult
from queuetie.provider_contract import validate_plugin, validate_plugin_module
from queuetie.provider_conformance import read_suite
from queuetie.provider_results import result_from_plugin, result_from_exception
from queuetie.provider_plugins import codex


class CodexProviderTests(unittest.TestCase):
    def parse(self, raw='gpt-5.2-codex', config=None):
        return codex.plugin.parse_model_spec(raw, config={} if config is None else config)

    def assert_code(self, raw, code, config=None):
        with self.assertRaises(InvalidModelSpecError) as raised:
            self.parse(raw, config)
        self.assertEqual([d.code for d in raised.exception.diagnostics], ['codex.' + code])

    def test_sdk_export_identity_and_signature(self):
        checked = validate_plugin_module(codex, provider_id='codex')
        self.assertEqual(checked, validate_plugin(codex.plugin, provider_id='codex'))
        self.assertEqual(checked.identity.api_version, 1)
        self.assertEqual(checked.identity.plugin_version, '1.0.0')
        self.assertEqual(checked.identity.description_schema, 'queuetie.codex.model.v1')
        with self.assertRaises(TypeError): codex.plugin.parse_model_spec('model')
        with self.assertRaises(TypeError): codex.plugin.parse_model_spec('model', {})

    def test_positive_corpus_exact_descriptions_and_diagnostics(self):
        for case in CASES:
            if not case['accepted']: continue
            with self.subTest(case=case['id']):
                result = self.parse(case['raw_spec'], case['config'])
                self.assertIs(type(result), ModelSpecResult)
                self.assertEqual(result.description, case['expected']['description'])
                self.assertEqual([d.code for d in result.diagnostics], case['expected']['diagnostic_codes'])
                self.assertTrue(all(d.severity == 'warning' and d.start is d.end is None for d in result.diagnostics))
                validate_description(result.description)
                json.dumps(result.description, ensure_ascii=True, allow_nan=False)

    def test_negative_corpus_preserves_error_kind_code_and_static_message(self):
        for case in CASES:
            if case['accepted']: continue
            with self.subTest(case=case['id']):
                error_type = (InvalidModelSpecError if case['expected']['error_kind'] == 'model_spec'
                              else InvalidProviderConfigError)
                with self.assertRaises(error_type) as raised:
                    codex.plugin.parse_model_spec(case['raw_spec'], config=case['config'])
                self.assertIs(type(raised.exception), error_type)
                diagnostic, = raised.exception.diagnostics
                self.assertEqual(diagnostic.code, case['expected']['code'])
                self.assertEqual(diagnostic.message, MESSAGES[diagnostic.code])
                self.assertEqual(diagnostic.severity, 'error')
                self.assertIsNone(diagnostic.start); self.assertIsNone(diagnostic.end)

    def test_every_positive_crosses_strict_detached_host_boundary(self):
        identity = validate_plugin(codex.plugin, provider_id='codex').identity
        for case in CASES:
            if not case['accepted']: continue
            with self.subTest(case=case['id']):
                result = self.parse(case['raw_spec'], case['config'])
                resolution = result_from_plugin({'provider':'codex','spec':case['raw_spec']}, identity, result)
                self.assertEqual(resolution.status, 'valid')
                result.description.clear()
                self.assertEqual(resolution.description, case['expected']['description'])
                self.assertEqual(resolution.model_override['spec'], case['raw_spec'])

    def test_configuration_errors_are_plugin_errors_not_invalid_model(self):
        identity = validate_plugin(codex.plugin, provider_id='codex').identity
        try:
            self.parse('gpt-5.2-codex', {'unknown_model_policy':'invalid'})
        except InvalidProviderConfigError as error:
            outcome = result_from_exception({'provider':'codex','spec':'gpt-5.2-codex'}, identity, error)
        self.assertEqual((outcome.status, outcome.reason), ('plugin_error','invalid_provider_config'))
        self.assertIsNone(outcome.description)

    def test_configuration_is_required_first_and_never_mutated(self):
        for raw in (None, 'bad!', '\0', ' ', 'x' * 17000):
            with self.assertRaises(InvalidProviderConfigError):
                self.parse(raw, {'unknown_model_policy':'invalid'})
        config = {'unknown_model_policy':'warn'}; before = deepcopy(config)
        self.parse(config=MappingProxyType(config))
        self.assertEqual(config, before)
        with self.assertRaises(InvalidProviderConfigError): self.parse(config={1:'warn'})

    def test_syntax_help_examples_and_detached_declared_configuration(self):
        self.assertIs(type(codex.plugin.syntax_help), str)
        for name in ('model', *codex.OPTION_ORDER, 'unknown_model_policy', '16384', '256', '16'):
            self.assertIn(name, codex.plugin.syntax_help)
        self.assertGreaterEqual(len(codex.plugin.examples), 4)
        for raw in codex.plugin.examples:
            validate_description(self.parse(raw).description)
        schema = codex.plugin.configuration_schema
        self.assertEqual(schema['properties']['unknown_model_policy']['enum'], ['warn','reject'])
        self.assertFalse(schema['additionalProperties'])
        schema['properties'].clear()
        self.assertIn('unknown_model_policy', codex.plugin.configuration_schema['properties'])

    def test_packaged_data_is_exactly_the_frozen_revision(self):
        directory = Path(codex.__file__).parent / 'codex_data'
        for name in ('capabilities.json', 'description-schema.json', 'sources.json'):
            self.assertEqual((directory/name).read_bytes(), (FIXTURES/name).read_bytes())
        raw = (directory/'capabilities.json').read_bytes()
        self.assertLessEqual(len(raw), codex.CAPABILITY_MAX_BYTES)
        self.assertEqual(hashlib.sha256(raw).hexdigest(), codex.CAPABILITY_SHA256)
        self.assertEqual(json.loads(raw)['revision'], codex.CAPABILITY_REVISION)
        self.assertEqual(codex.GRAMMAR_VERSION, 1)

    def test_data_revision_pin_rejects_damage_without_reclassifying_input(self):
        loader = codex.__spec__.loader
        for raw in (b'{}', b'[]', b'not json', b'x' * (codex.CAPABILITY_MAX_BYTES + 1), 'wrong type'):
            with patch.object(loader, 'get_data', return_value=raw):
                with self.subTest(raw_type=type(raw)), self.assertRaises(RuntimeError):
                    codex._load_capabilities()
        with patch.object(loader, 'get_data', side_effect=FileNotFoundError):
            with self.assertRaises(FileNotFoundError): codex._load_capabilities()

    def test_capability_table_is_transitively_immutable(self):
        with self.assertRaises(TypeError): codex._KNOWLEDGE['new'] = {}
        row = codex._KNOWLEDGE['gpt-5.2']
        with self.assertRaises(TypeError): row['documented_defaults']['model_reasoning_effort']['value'] = 'bad'
        with self.assertRaises(TypeError): row['supported_effort_values'][0] = 'bad'

    def test_result_mutation_never_poisons_subsequent_results(self):
        raw = spec('gpt-5.2', model_reasoning_effort='high')
        first = self.parse(raw); second = self.parse(raw)
        first.description['documented_defaults']['model_reasoning_effort']['value'] = 'bad'
        first.description['capability_check']['documented_options'].clear()
        first.description['requested']['model'] = 'bad'
        self.assertEqual(self.parse(raw), second)

    def test_complete_corpus_is_deterministic_across_repetitions_and_instances(self):
        other = codex.CodexProvider()
        for case in CASES:
            if not case['accepted']: continue
            a = self.parse(case['raw_spec'], case['config'])
            b = other.parse_model_spec(case['raw_spec'], config=case['config'])
            self.assertEqual(json.dumps(a.description, sort_keys=True), json.dumps(b.description, sort_keys=True))
            self.assertEqual(a.diagnostics, b.diagnostics)

    def test_structured_spec_decoded_once_bare_spec_never_decoded(self):
        with patch.object(codex.json, 'loads', wraps=json.loads) as loads:
            self.parse(spec(model_reasoning_effort='high'))
            self.assertEqual(loads.call_count, 1)
        with patch.object(codex.json, 'loads', side_effect=AssertionError('unexpected JSON parse')):
            self.parse('gpt-5.2-codex')

    def test_no_file_network_process_or_environment_access_during_parse(self):
        import os, socket, subprocess
        forbidden = AssertionError('ambient operation')
        with ExitStack() as stack:
            for target in ('builtins.open','io.open','os.open','os.getenv','os.environ.get',
                           'os.environ.__class__.__getitem__','pathlib.Path.home',
                           'socket.socket','socket.getaddrinfo','subprocess.Popen','os.system'):
                stack.enter_context(patch(target, side_effect=forbidden))
            for case in CASES:
                if case['accepted']:
                    self.assertEqual(self.parse(case['raw_spec'], case['config']).description, case['expected']['description'])

    def test_no_reference_or_vendor_import_dependency(self):
        tree = ast.parse(Path(codex.__file__).read_text())
        imports = {node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)}
        imports |= {alias.name for node in ast.walk(tree) if isinstance(node, ast.Import) for alias in node.names}
        self.assertNotIn('codex_grammar_contract', imports)
        for name in imports:
            self.assertTrue(name == 'queuetie.provider_api' or name.split('.')[0] in sys.stdlib_module_names, name)
        initializer = ast.parse((Path(codex.__file__).parent/'__init__.py').read_text())
        self.assertFalse(any(isinstance(node, (ast.Import, ast.ImportFrom)) for node in ast.walk(initializer)))

    def test_unexpected_programming_failure_and_interrupt_are_not_invalid_specs(self):
        for error in (RuntimeError('defect'), TypeError('defect'), KeyboardInterrupt(), SystemExit(3)):
            with self.subTest(error=type(error)), patch.object(codex, '_parse', side_effect=error):
                with self.assertRaises(type(error)): self.parse('gpt-5.2-codex')

    def test_exact_raw_text_and_member_order_are_preserved(self):
        raw = ' \r\n{"model_verbosity":"low", "mo\\u0064el":"gpt-5.2", "model_reasoning_summary":"none"}\t'
        result = self.parse(raw)
        self.assertEqual(result.description['raw_spec'], raw)
        self.assertEqual(list(result.description['requested']), ['model','model_reasoning_summary','model_verbosity'])
        self.assertEqual(result.description['capability_check']['unverified_options'], ['model_reasoning_summary','model_verbosity'])

    def test_omission_explicit_default_and_documented_default_are_distinct(self):
        omitted = self.parse('gpt-5.2').description
        explicit = self.parse(spec('gpt-5.2', model_reasoning_effort='none')).description
        different = self.parse(spec('gpt-5.2', model_reasoning_effort='high')).description
        self.assertNotIn('model_reasoning_effort', omitted['requested'])
        self.assertEqual(explicit['requested']['model_reasoning_effort'], 'none')
        self.assertEqual(different['requested']['model_reasoning_effort'], 'high')
        self.assertEqual(omitted['documented_defaults'], explicit['documented_defaults'])
        self.assertEqual(explicit['documented_defaults'], different['documented_defaults'])
        self.assertFalse(different['capability_check']['effective_defaults_resolved'])
        self.assertFalse(different['capability_check']['service_verified'])

    def test_aliases_snapshots_and_lookalikes_never_borrow_capabilities(self):
        for model in ('gpt-5.2-2025-12-11', 'gpt-5-codex'):
            result = self.parse(spec(model, model_reasoning_effort='future'), {'unknown_model_policy':'reject'})
            self.assertEqual([d.code for d in result.diagnostics], ['codex.unverified_capabilities'])
            self.assertEqual(result.description['requested']['model'], model)
        for model in ('gpt-5.2-codex-new','GPT-5.2-CODEX','vendor/gpt-5.2-codex','codex','latest'):
            result = self.parse(spec(model, model_reasoning_effort='none'))
            self.assertEqual([d.code for d in result.diagnostics], ['codex.unknown_model','codex.unverified_capabilities'])
            self.assert_code(spec(model), 'unknown_model', {'unknown_model_policy':'reject'})

    def test_known_unsupported_effort_is_not_downgraded_into_a_warning(self):
        for policy in ('warn','reject'):
            self.assert_code(spec(model_reasoning_effort='none',model_verbosity='low'),
                             'unsupported_effort', {'unknown_model_policy':policy})

    def test_codex_client_ultra_is_not_rejected_by_api_only_effort_lists(self):
        # 34.01 regression: Astra/ultra was rejected because the API list stops at max.
        raw = '{"model":"gpt-6-astra","model_reasoning_effort":"ultra"}'
        for policy in ('warn', 'reject'):
            result = self.parse(raw, {'unknown_model_policy':policy})
            self.assertEqual(result.diagnostics, ())
            self.assertEqual(result.description['raw_spec'], raw)
            self.assertEqual(result.description['requested'], {'model':'gpt-6-astra','model_reasoning_effort':'ultra'})
            check = result.description['capability_check']
            self.assertEqual((check['revision'], check['documented_options']),
                             ('codex-capabilities-2026-10-17.1', ['model_reasoning_effort']))
            self.assertFalse(check['service_verified']); self.assertFalse(check['effective_defaults_resolved'])
        row = codex._KNOWLEDGE['gpt-6-astra']
        self.assertNotIn('ultra', row['api_effort_values'])
        self.assertIn('ultra', row['codex_effort_values'])
        for model in ('gpt-6.1-sol', 'gpt-6-sol'):
            self.assertEqual(self.parse(spec(model, model_reasoning_effort='ultra')).diagnostics, ())
        for model in ('gpt-5.2', 'gpt-5.2-codex'):
            result = self.parse(spec(model, model_reasoning_effort='ultra'))
            self.assertEqual([d.code for d in result.diagnostics], ['codex.unverified_capabilities'])
            self.assertEqual(result.description['requested']['model_reasoning_effort'], 'ultra')

    def test_documented_incompatibilities_and_existing_requests_keep_their_outcomes(self):
        for model, effort in (('gpt-6-astra','none'), ('gpt-6-astra','minimal'), ('gpt-6.1-sol','none'),
                              ('gpt-6.1-sol','minimal'), ('gpt-6-luna','ultra'), ('gpt-5.2-codex','none'),
                              ('gpt-5.2-codex','max'), ('gpt-5.2','max')):
            for policy in ('warn', 'reject'):
                self.assert_code(spec(model, model_reasoning_effort=effort), 'unsupported_effort',
                                 {'unknown_model_policy':policy})
        for model, effort in (('gpt-6-astra','xhigh'), ('gpt-6-astra','max'), ('gpt-6.1-sol','xhigh'),
                              ('gpt-6.1-sol','max'), ('gpt-5.2-codex','xhigh'), ('gpt-6-sol','none')):
            raw = spec(model, model_reasoning_effort=effort)
            result = self.parse(raw)
            self.assertEqual(result.diagnostics, ())
            self.assertEqual(result.description['raw_spec'], raw)
            self.assertEqual(result.description['capability_check']['documented_options'], ['model_reasoning_effort'])

    def test_sol_6_1_description_is_exact_and_api_default_is_only_an_annotation(self):
        result = self.parse(spec('gpt-6.1-sol', model_reasoning_effort='high'))
        self.assertEqual(result.description['capability_check']['identity_kind'], 'named-model')
        self.assertEqual(result.description['requested'], {'model':'gpt-6.1-sol','model_reasoning_effort':'high'})
        self.assertEqual(result.description['documented_defaults'], {'model_reasoning_effort':
                         {'value':'medium','scope':'api-model','source':'api-gpt-6.1-sol'}})
        self.assertFalse(result.description['capability_check']['effective_defaults_resolved'])

    def test_contradictory_effort_evidence_fails_closed_as_a_plugin_defect(self):
        table = json.loads((FIXTURES/'capabilities.json').read_bytes())
        table['models']['gpt-6-astra']['unsupported_effort_values'].append('ultra')
        raw = json.dumps(table, indent=2, ensure_ascii=True).encode() + b'\n'
        with patch.object(codex, 'CAPABILITY_SHA256', hashlib.sha256(raw).hexdigest()), \
             patch.object(codex.__spec__.loader, 'get_data', return_value=raw):
            with self.assertRaisesRegex(RuntimeError, 'contradictory'):
                codex._load_capabilities()

    def test_unknown_option_duplicate_and_unicode_edges(self):
        self.assert_code('{"model":"m","mo\\u0064el":"m"}', 'duplicate_option')
        self.assert_code('{"model":"m","x":{"a":1,"a":2}}', 'duplicate_option')
        self.assert_code('{"model":"m","profile":"x"}', 'unknown_option')
        for raw in ('\ufeffgpt-5.2-codex','\u00a0gpt-5.2-codex', 'gpt-5.2-cоdex'):
            self.assert_code(raw, 'model_identifier')
        self.assert_code('{"model":"\\ud800"}', 'model_identifier')

    def test_json_depth_boundary_and_braces_inside_strings(self):
        self.assert_code('['*16+'0'+']'*16, 'object_required')
        self.assert_code('['*17+'0'+']'*17, 'invalid_json')
        self.assert_code(json.dumps({'model':'m','profile':'['*20}), 'unknown_option')

    def test_long_integer_classification_is_independent_of_digit_limit(self):
        raw = '{"model":' + '1'*5000 + '}'
        old = sys.get_int_max_str_digits()
        try:
            for limit in (640, 0, 4300):
                sys.set_int_max_str_digits(limit)
                self.assert_code(raw, 'option_type')
                self.assert_code('1'*5000, 'object_required')
        finally: sys.set_int_max_str_digits(old)

    def test_nonfinite_and_scalar_top_levels_remain_invalid(self):
        for raw in ('NaN', 'Infinity','-Infinity','1e10000','{"model":1e10000}'):
            self.assert_code(raw, 'invalid_json')
        for raw in ('null','true','false','123','1.5','"model"','[]'):
            self.assert_code(raw, 'object_required')
        self.assertEqual(self.parse('{"model":"123"}').description['requested']['model'], '123')

    def test_native_byte_and_model_length_boundaries(self):
        raw = 'gpt-5.2-codex'; exact = raw + ' '*(16384-len(raw))
        self.assertEqual(self.parse(exact).description['raw_spec'], exact)
        self.assert_code(exact+' ', 'spec_size')
        self.parse('m'*256)
        self.assert_code('m'*257, 'model_identifier')

    def test_diagnostics_never_echo_untrusted_values_or_create_spans(self):
        for raw, config in [(spec(profile='secret\x1b[31m'), {}), ('bad!', {'api_key':'secret\x1b[31m'})]:
            with self.assertRaises((InvalidModelSpecError, InvalidProviderConfigError)) as raised:
                self.parse(raw, config)
            self.assertNotIn('secret', str(raised.exception))
            self.assertNotIn('\x1b', str(raised.exception))
            for diagnostic in raised.exception.diagnostics:
                self.assertIsNone(diagnostic.start); self.assertIsNone(diagnostic.end)

    def test_declaration_lists_all_data_and_packaging_is_unconditional(self):
        root = Path(codex.__file__).parent
        declaration = json.loads((root/'codex.provider.json').read_text())
        self.assertEqual(declaration, {'schema_version':1,'files':[
            'codex_data/capabilities.json','codex_data/description-schema.json','codex_data/sources.json']})
        import tomllib
        project = tomllib.loads((ROOT/'pyproject.toml').read_text())
        self.assertEqual(project['project']['dependencies'], [])
        self.assertEqual(project['tool']['setuptools']['package-data']['queuetie.provider_plugins'],
                         ['*.provider.json','codex_data/*.json','claude_data/*.json','grok_data/*.json',
                          'kimi_data/*.json','deepseek_data/*.json'])

    def test_public_conformance_suites_cover_exactly_every_worker_eligible_fixture(self):
        index = json.loads((FIXTURES/'conformance-index.json').read_text())
        mapped = index['mapped']; expected = {case['id'] for case in CASES
                                             if case['native_input_valid'] and type(case['config']) is dict}
        self.assertEqual(Counter(row['fixture_id'] for row in mapped), Counter(expected))
        self.assertEqual({row['id'] for row in index['direct_only']}, {case['id'] for case in CASES} - expected)
        sources = {case['id']:case for case in CASES}
        count = 0
        for path in SUITES:
            suite = read_suite(path).to_dict(); count += len(suite['cases'])
            lookup = {row['case_id']:row['fixture_id'] for row in mapped if row['suite'] == path.name}
            self.assertEqual(set(lookup), {case['id'] for case in suite['cases']})
            for case in suite['cases']:
                original = sources[lookup[case['id']]]
                self.assertEqual(case['spec'], original['raw_spec'])
                self.assertEqual(case['config'], original['config'])
                self.assertEqual(case['expect']['description'], original['expected'].get('description'))
                codes = original['expected'].get('diagnostic_codes', [original['expected'].get('code')])
                if not original['accepted']:
                    codes = [case['expect']['reason'], *codes]
                self.assertEqual([d['code'] for d in case['expect']['diagnostics']], codes)
        self.assertEqual(count, 235)
