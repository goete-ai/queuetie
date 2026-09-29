"""18.02 real plugin versus the independent, unchanged 18.01 raw corpus."""
import ast
from collections import Counter
from contextlib import ExitStack
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys
from types import MappingProxyType
import unittest
from unittest.mock import patch

from claude_provider_support import CASES, FIXTURES, MESSAGES, ROOT, SUITES, spec
from claude_grammar_contract import PROFILE, KNOWLEDGE, validate_description
from queuetie.provider_api import InvalidModelSpecError, InvalidProviderConfigError, ModelSpecResult
from queuetie.provider_contract import validate_plugin, validate_plugin_module
from queuetie.provider_conformance import read_suite
from queuetie.provider_results import result_from_plugin, result_from_exception
from queuetie.provider_plugins import claude


class ClaudeProviderTests(unittest.TestCase):
    def parse(self, raw='claude-opus-4-6', config=None):
        return claude.plugin.parse_model_spec(raw, config={} if config is None else config)

    def assert_code(self, raw, code, config=None):
        with self.assertRaises(InvalidModelSpecError) as raised:
            self.parse(raw, config)
        self.assertEqual([d.code for d in raised.exception.diagnostics], ['claude.' + code])

    def test_public_plugin_export_identity_and_required_call_shape(self):
        checked = validate_plugin_module(claude, provider_id='claude')
        self.assertEqual(checked, validate_plugin(claude.plugin, provider_id='claude'))
        self.assertEqual(checked.identity.api_version, 1)
        self.assertEqual(checked.identity.plugin_version, '1.0.0')
        self.assertEqual(checked.identity.description_schema, 'queuetie.claude.model.v1')
        self.assertEqual(claude.plugin.grammar_version, PROFILE['grammar_version'])
        self.assertEqual(claude.plugin.capability_revision, PROFILE['capability_revision'])
        with self.assertRaises(TypeError): claude.plugin.parse_model_spec('model')
        with self.assertRaises(TypeError): claude.plugin.parse_model_spec('model', {})

    def test_every_positive_corpus_description_and_warning(self):
        for case in CASES:
            if not case['accepted']: continue
            with self.subTest(case=case['id']):
                result = self.parse(case['raw_spec'], case['config'])
                self.assertIs(type(result), ModelSpecResult)
                self.assertEqual(result.description, case['expected']['description'])
                self.assertEqual([d.code for d in result.diagnostics], case['expected']['diagnostic_codes'])
                for diagnostic in result.diagnostics:
                    self.assertEqual(diagnostic.severity, 'warning')
                    self.assertEqual(diagnostic.message, MESSAGES[diagnostic.code])
                    self.assertIsNone(diagnostic.start); self.assertIsNone(diagnostic.end)
                validate_description(result.description)
                json.dumps(result.description, ensure_ascii=True, allow_nan=False)

    def test_every_negative_corpus_error_kind_code_and_diagnostic(self):
        for case in CASES:
            if case['accepted']: continue
            with self.subTest(case=case['id']):
                error_type = (InvalidModelSpecError if case['expected']['error_kind'] == 'model_spec'
                              else InvalidProviderConfigError)
                with self.assertRaises(error_type) as raised:
                    claude.plugin.parse_model_spec(case['raw_spec'], config=case['config'])
                self.assertIs(type(raised.exception), error_type)
                diagnostic, = raised.exception.diagnostics
                self.assertEqual(diagnostic.code, case['expected']['code'])
                self.assertEqual(diagnostic.message, MESSAGES[diagnostic.code])
                self.assertEqual(diagnostic.severity, 'error')
                self.assertIsNone(diagnostic.start); self.assertIsNone(diagnostic.end)

    def test_complete_success_corpus_crosses_detached_strict_host_boundary(self):
        identity = validate_plugin(claude.plugin, provider_id='claude').identity
        for case in CASES:
            if not case['accepted']: continue
            with self.subTest(case=case['id']):
                result = self.parse(case['raw_spec'], case['config'])
                resolution = result_from_plugin({'provider':'claude','spec':case['raw_spec']}, identity, result)
                self.assertEqual(resolution.status, 'valid')
                result.description.clear()
                self.assertEqual(resolution.description, case['expected']['description'])
                self.assertEqual(resolution.model_override['spec'], case['raw_spec'])

    def test_config_is_required_checked_first_and_never_mutated(self):
        for raw in (None, 'bad!', '\0', ' ', 'x' * 17000):
            with self.assertRaises(InvalidProviderConfigError):
                self.parse(raw, {'unknown_model_policy':'invalid'})
        config = {'unknown_model_policy':'warn'}; before = deepcopy(config)
        self.parse(config=MappingProxyType(config))
        self.assertEqual(config, before)
        for bad in (None, [], 'warn', 1, {1:'warn'}):
            with self.assertRaises(InvalidProviderConfigError):
                claude.plugin.parse_model_spec('claude-opus-4-6', config=bad)

    def test_configuration_rejection_is_not_invalid_model(self):
        identity = validate_plugin(claude.plugin, provider_id='claude').identity
        with self.assertRaises(InvalidProviderConfigError) as raised:
            self.parse('bad!', {'unknown_model_policy':'invalid'})
        result = result_from_exception({'provider':'claude','spec':'bad!'}, identity, raised.exception)
        self.assertEqual((result.status, result.reason), ('plugin_error','invalid_provider_config'))
        self.assertIsNone(result.description)

    def test_syntax_help_examples_and_detached_declared_configuration(self):
        for name in ('model','effort','thinking','budget_tokens','unknown_model_policy','16384','256','16','offline'):
            self.assertIn(name, claude.plugin.syntax_help)
        self.assertGreaterEqual(len(claude.plugin.examples), 4)
        for raw in claude.plugin.examples:
            validate_description(self.parse(raw).description)
        schema = claude.plugin.configuration_schema
        self.assertEqual(schema['properties']['unknown_model_policy']['enum'], ['warn','reject'])
        self.assertFalse(schema['additionalProperties'])
        schema['properties'].clear()
        self.assertIn('unknown_model_policy', claude.plugin.configuration_schema['properties'])

    def test_package_data_is_exact_bounded_frozen_revision_and_is_declared(self):
        directory = Path(claude.__file__).parent / 'claude_data'
        names = ('capabilities.json', 'description-schema.json', 'sources.json')
        for name in names:
            self.assertEqual((directory/name).read_bytes(), (FIXTURES/name).read_bytes())
        raw = (directory/'capabilities.json').read_bytes()
        self.assertLessEqual(len(raw), claude.CAPABILITY_MAX_BYTES)
        self.assertEqual(hashlib.sha256(raw).hexdigest(), claude.CAPABILITY_SHA256)
        self.assertEqual(claude.CAPABILITY_REVISION, KNOWLEDGE['revision'])
        self.assertEqual(len(claude._KNOWLEDGE), 19)
        declaration = json.loads((directory.parent/'claude.provider.json').read_text())
        self.assertEqual(declaration, {'schema_version':1,'files':['claude_data/'+name for name in names]})
        import tomllib
        package = tomllib.loads((ROOT/'pyproject.toml').read_text())['tool']['setuptools']['package-data']
        self.assertIn('claude_data/*.json', package['queuetie.provider_plugins'])

    def test_damaged_or_missing_data_stays_a_plugin_defect(self):
        loader = claude.__spec__.loader
        for raw in (b'{}', b'bad', b' '*(claude.CAPABILITY_MAX_BYTES+1), 'not bytes'):
            with self.subTest(raw_type=type(raw)), patch.object(loader, 'get_data', return_value=raw):
                with self.assertRaises(RuntimeError): claude._load_capabilities()
        with patch.object(loader, 'get_data', side_effect=FileNotFoundError):
            with self.assertRaises(FileNotFoundError): claude._load_capabilities()

    def test_table_is_transitively_immutable_including_restrictions(self):
        with self.assertRaises(TypeError): claude._KNOWLEDGE['new'] = {}
        row = claude._KNOWLEDGE['claude-opus-5']
        with self.assertRaises(TypeError): row['documented_defaults']['effort']['value'] = 'bad'
        with self.assertRaises(TypeError): row['effort_values'][0] = 'bad'
        with self.assertRaises(TypeError): row['forbidden_combinations'][0]['effort_values'][0] = 'bad'

    def test_results_are_detached_and_nested_mutation_never_poisoned(self):
        raw = spec(effort='high', thinking={'type':'enabled','budget_tokens':4096})
        first = self.parse(raw); second = self.parse(raw)
        first.description['requested']['thinking']['budget_tokens'] = 8192
        first.description['documented_defaults']['effort']['value'] = 'bad'
        first.description['capability_check']['documented_options'].clear()
        self.assertEqual(self.parse(raw), second)

    def test_positive_corpus_is_deterministic_across_repetitions_and_instances(self):
        other = claude.ClaudeProvider()
        for case in CASES:
            if not case['accepted']: continue
            a = self.parse(case['raw_spec'], case['config'])
            b = other.parse_model_spec(case['raw_spec'], config=case['config'])
            self.assertEqual(json.dumps(a.description, sort_keys=True), json.dumps(b.description, sort_keys=True))
            self.assertEqual(a.diagnostics, b.diagnostics)

    def test_structured_input_decodes_once_bare_input_never_decodes(self):
        with patch.object(claude.json, 'loads', wraps=json.loads) as loads:
            self.parse(spec(effort='high', thinking={'type':'adaptive'}))
            self.assertEqual(loads.call_count, 1)
        with patch.object(claude.json, 'loads', side_effect=AssertionError('unexpected JSON parse')):
            self.parse('claude-opus-4-6')

    def test_full_corpus_parse_has_no_file_network_process_or_environment_access(self):
        forbidden = AssertionError('ambient operation')
        with ExitStack() as stack:
            for target in ('builtins.open','io.open','os.open','os.getenv','os.environ.get',
                           'os.environ.__class__.__getitem__','pathlib.Path.home',
                           'socket.socket','socket.getaddrinfo','subprocess.Popen','os.system'):
                stack.enter_context(patch(target, side_effect=forbidden))
            for case in CASES:
                if case['accepted']:
                    self.assertEqual(self.parse(case['raw_spec'], case['config']).description, case['expected']['description'])
                else:
                    error = InvalidModelSpecError if case['expected']['error_kind']=='model_spec' else InvalidProviderConfigError
                    with self.assertRaises(error):
                        claude.plugin.parse_model_spec(case['raw_spec'], config=case['config'])

    def test_no_test_reference_or_vendor_dependency_and_lazy_initializer(self):
        tree = ast.parse(Path(claude.__file__).read_text())
        imports = {node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)}
        imports |= {a.name for node in ast.walk(tree) if isinstance(node, ast.Import) for a in node.names}
        for name in imports:
            self.assertTrue(name == 'queuetie.provider_api' or name.split('.')[0] in sys.stdlib_module_names, name)
        initializer = ast.parse((Path(claude.__file__).parent/'__init__.py').read_text())
        self.assertFalse(any(isinstance(n, (ast.Import, ast.ImportFrom)) for n in ast.walk(initializer)))

    def test_unexpected_failures_and_interrupts_are_not_spec_rejections(self):
        for error in (RuntimeError('defect'), TypeError('defect'), KeyboardInterrupt(), SystemExit(3)):
            with self.subTest(error=type(error)), patch.object(claude, '_parse', side_effect=error):
                with self.assertRaises(type(error)): self.parse()

    def test_raw_escapes_whitespace_and_stable_requested_order(self):
        raw = ' \r\n{"thinking":{"budget_tokens":4096,"type":"enabled"}, "mo\\u0064el":"claude-opus-4-6", "effort":"high"}\t'
        result = self.parse(raw).description
        self.assertEqual(result['raw_spec'], raw)
        self.assertEqual(list(result['requested']), ['model','effort','thinking'])
        self.assertEqual(result['capability_check']['documented_options'], ['effort','thinking.type'])
        self.assertEqual(result['capability_check']['unverified_options'], ['thinking.budget_tokens'])

    def test_omission_explicit_default_and_explicit_modes_remain_distinct(self):
        omitted = self.parse().description
        explicit = self.parse(spec(effort='high')).description
        self.assertNotIn('effort', omitted['requested'])
        self.assertEqual(explicit['requested']['effort'], 'high')
        self.assertEqual(omitted['documented_defaults'], explicit['documented_defaults'])
        for thinking in ({'type':'adaptive'}, {'type':'disabled'}, {'type':'enabled','budget_tokens':4096}):
            d = self.parse(spec(thinking=thinking)).description
            self.assertEqual(d['requested']['thinking'], thinking)
            self.assertNotIn('effort', d['requested'])
            for flag in ('service_verified','effective_defaults_resolved','alias_resolved'):
                self.assertIs(d['capability_check'][flag], False)

    def test_all_symbolic_rows_preserved_even_with_strict_known_policy(self):
        for model, row in KNOWLEDGE['models'].items():
            if not row['symbolic']: continue
            result = self.parse(spec(model, effort='max', thinking={'type':'adaptive'}), {'unknown_model_policy':'reject'})
            self.assertEqual(result.description['requested']['model'], model)
            self.assertEqual(result.description['capability_check']['documented_options'], [])
            self.assertEqual(result.description['documented_defaults'], {})
            self.assertEqual([d.code for d in result.diagnostics], ['claude.symbolic_model','claude.unverified_capabilities'])

    def test_lookalikes_never_borrow_capabilities_or_resolve_aliases(self):
        for model in ('claude-opus-4-6[1m]', 'CLAUDE-OPUS-4-6', 'vendor/claude-opus-4-6', 'claude-opus-4-6-20991231'):
            result = self.parse(spec(model, effort='xhigh'))
            self.assertEqual(result.description['requested']['model'], model)
            self.assertEqual([d.code for d in result.diagnostics], ['claude.unknown_model','claude.unverified_capabilities'])
            self.assert_code(spec(model), 'unknown_model', {'unknown_model_policy':'reject'})

    def test_known_exclusions_and_pairs_reject_never_clamp_or_substitute(self):
        for policy in ('warn','reject'):
            config = {'unknown_model_policy':policy}
            self.assert_code(spec(effort='xhigh'), 'unsupported_effort', config)
            self.assert_code(spec('claude-haiku-4-5-20251001', effort='low'), 'unsupported_effort', config)
            self.assert_code(spec('claude-opus-4-7', thinking={'type':'enabled','budget_tokens':4096}), 'unsupported_thinking', config)
            self.assert_code(spec('claude-opus-5', effort='max', thinking={'type':'disabled'}), 'unsupported_combination', config)
            self.assert_code(spec('claude-sonnet-5-5', effort='xhigh', thinking={'type':'between_tools'}), 'unsupported_combination', config)

    def test_budget_integer_limits_and_lexemes_never_round(self):
        for n in (claude.BUDGET_MINIMUM, claude.BUDGET_MAXIMUM):
            raw = spec(thinking={'type':'enabled','budget_tokens':n})
            self.assertEqual(self.parse(raw).description['requested']['thinking']['budget_tokens'], n)
        for token, code in [('1024.0','option_type'), ('1.024e3','option_type'), ('true','option_type'),
                            ('"1024"','option_type'), ('1023','budget_range'), ('9007199254740992','budget_range'),
                            ('9'*5000,'budget_range'), ('-'+'9'*5000,'budget_range')]:
            self.assert_code('{"model":"claude-opus-4-6","thinking":{"type":"enabled","budget_tokens":'+token+'}}', code)

    def test_large_integer_behavior_independent_of_python_digit_limit(self):
        before = sys.get_int_max_str_digits()
        self.addCleanup(sys.set_int_max_str_digits, before)
        for limit in (640, 0):
            sys.set_int_max_str_digits(limit)
            self.test_budget_integer_limits_and_lexemes_never_round()

    def test_public_conformance_suites_preserve_all_worker_eligible_expectations(self):
        index = json.loads((FIXTURES/'conformance-index.json').read_text())
        by_fixture = {case['id']:case for case in CASES}
        mapped = {row['case_id']:row for row in index['mapped']}
        self.assertEqual(len(mapped), len(index['mapped']))
        ids = []
        for path in SUITES:
            suite = read_suite(path).to_dict()
            self.assertLessEqual(len(suite['cases']), 64)
            for row in suite['cases']:
                ids.append(row['id']); source = by_fixture[mapped[row['id']]['fixture_id']]
                self.assertEqual(mapped[row['id']]['suite'], path.name)
                self.assertEqual(row['spec'], source['raw_spec'])
                self.assertEqual(row['config'], source['config'])
                expect = row['expect']
                if source['accepted']:
                    self.assertEqual(expect['status'], 'valid')
                    self.assertEqual(expect['description'], source['expected']['description'])
                    self.assertEqual([d['code'] for d in expect['diagnostics']], source['expected']['diagnostic_codes'])
                else:
                    reason = 'invalid_model_spec' if source['expected']['error_kind']=='model_spec' else 'invalid_provider_config'
                    self.assertEqual(expect['reason'], reason)
                    self.assertIsNone(expect['description'])
                    self.assertEqual([d['code'] for d in expect['diagnostics']], [reason,source['expected']['code']])
        self.assertEqual(Counter(ids), Counter(mapped.keys()))
        eligible = {case['id'] for case in CASES if case['native_input_valid'] and type(case['config']) is dict}
        self.assertEqual({r['fixture_id'] for r in index['mapped']}, eligible)
        direct = {r['fixture_id'] for r in index['direct_only']}
        self.assertEqual(eligible | direct, set(by_fixture))
        self.assertFalse(eligible & direct)
        self.assertTrue(all(row['reason'] for row in index['direct_only']))
