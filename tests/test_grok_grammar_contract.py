"""19.01 specification/corpus tests; no runtime Grok implementation is exported.

Subtests replay the independently authored literal corpus; their count is not
an extra unittest count. Runtime provider/worker qualification belongs to 19.02.
"""
from collections.abc import Mapping
from contextlib import ExitStack
from copy import deepcopy
from datetime import date
import json
from pathlib import Path
import re
from types import MappingProxyType
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit

import grok_grammar_contract as reference
from grok_grammar_contract import (
    ContractViolation, DESCRIPTION_SCHEMA, DescriptionViolation, FIXTURES,
    KNOWLEDGE, OPTION_ORDER, PROFILE, _schema_check, interpret_spec,
    validate_description,
)
from queuetie.errors import TaskError
from queuetie.model_overrides import validate_model_override
from queuetie.provider_api import (
    Diagnostic, InvalidModelSpecError, InvalidProviderConfigError, ModelSpecResult,
)
from queuetie.provider_contract import PluginIdentity
from queuetie.provider_results import result_from_exception, result_from_plugin

ROOT = Path(__file__).resolve().parents[1]
CORPUS = json.loads((FIXTURES / 'cases.json').read_text(encoding='utf-8'))
CASES = CORPUS['cases']
SOURCE_RECORD = json.loads((FIXTURES / 'sources.json').read_text(encoding='utf-8'))
SOURCES = {row['id']: row for row in SOURCE_RECORD['sources']}
IDENTITY = PluginIdentity(1, 'grok', 'contract-fixture-1', PROFILE['description_schema'])


def spec(model='grok-4.7', **options):
    return json.dumps({'model': model, **options}, ensure_ascii=True, separators=(',', ':'))


def description(raw='grok-4.7', config=None):
    return interpret_spec(raw, config={} if config is None else config).description


class GrokGrammarContractTests(unittest.TestCase):
    def assert_code(self, raw, code, config=None, kind='model_spec'):
        with self.assertRaises(ContractViolation) as caught:
            interpret_spec(raw, config={} if config is None else config)
        self.assertEqual(caught.exception.code, 'grok.' + code)
        self.assertEqual(caught.exception.kind, kind)
        self.assertFalse(hasattr(caught.exception, 'description'))

    def test_fixture_identity_versions_and_required_coverage_categories(self):
        self.assertEqual(PROFILE['owner_task'], '19.01')
        self.assertEqual(PROFILE['provider_id'], 'grok')
        self.assertEqual(PROFILE['provider_api_version'], 1)
        self.assertEqual(PROFILE['grammar_version'], 1)
        self.assertEqual(PROFILE['description_schema'], 'queuetie.grok.model.v1')
        self.assertEqual(PROFILE['runtime_provider_implemented_by'], '19.02')
        self.assertEqual(PROFILE['installed_workflows_owned_by'], '19.03')
        self.assertFalse(hasattr(reference, 'PLUGIN'))
        self.assertFalse(hasattr(reference, 'plugin'))
        for key in ('fixture_schema', 'grammar_version', 'description_schema', 'capability_revision'):
            self.assertEqual(PROFILE[key], CORPUS[key])
        self.assertEqual(KNOWLEDGE['revision'], PROFILE['capability_revision'])
        self.assertEqual(SOURCE_RECORD['review_revision'], KNOWLEDGE['revision'])
        self.assertEqual(DESCRIPTION_SCHEMA['$id'], 'urn:queuetie:grok:model:v1')
        self.assertEqual(len(CASES), 276)
        self.assertEqual(sum(case['accepted'] for case in CASES), 70)
        self.assertEqual(len({case['id'] for case in CASES}), len(CASES))
        self.assertLessEqual({'omitted', 'explicit_default', 'alias', 'malformed',
            'duplicate', 'whitespace_unicode', 'forward_compatible', 'strict_unknown',
            'wrong_type', 'boundary', 'known_unsupported_combination', 'surface',
            'config', 'excluded_option', 'partial_knowledge', 'precedence'},
            {case['category'] for case in CASES})
        for case in CASES:
            self.assertTrue(case['rationale'], case['id'])
            self.assertEqual(set(case), {'id', 'category', 'raw_spec', 'config',
                'native_input_valid', 'accepted', 'source_ids', 'rationale', 'expected'})

    def test_all_raw_corpus_expectations_and_complete_positive_descriptions(self):
        for case in CASES:
            with self.subTest(case=case['id']):
                if case['accepted']:
                    result = interpret_spec(case['raw_spec'], config=case['config'])
                    self.assertEqual(result.description, case['expected']['description'])
                    self.assertEqual(list(result.diagnostic_codes), case['expected']['diagnostic_codes'])
                    validate_description(result.description)
                    self.assertEqual(json.loads(json.dumps(result.description, allow_nan=False)),
                                     result.description)
                else:
                    with self.assertRaises(ContractViolation) as caught:
                        interpret_spec(case['raw_spec'], config=case['config'])
                    self.assertEqual(caught.exception.code, case['expected']['code'])
                    self.assertEqual(caught.exception.kind, case['expected']['error_kind'])

    def test_every_declared_error_and_warning_has_a_fixture(self):
        model = {c['expected']['code'] for c in CASES if not c['accepted']
                 and c['expected']['error_kind'] == 'model_spec'}
        config = {c['expected']['code'] for c in CASES if not c['accepted']
                  and c['expected']['error_kind'] == 'provider_config'}
        warnings = {code for c in CASES if c['accepted'] for code in c['expected']['diagnostic_codes']}
        self.assertEqual(model, set(PROFILE['model_error_codes']))
        self.assertEqual(config, set(PROFILE['config_error_codes']))
        self.assertEqual(warnings, set(PROFILE['warning_codes']))

    def test_primary_source_provenance_is_dated_without_invented_revision(self):
        self.assertEqual(len(SOURCES), len(SOURCE_RECORD['sources']))
        for row in SOURCES.values():
            with self.subTest(source=row['id']):
                self.assertEqual(date.fromisoformat(row['retrieved_on_utc']), date(2026, 10, 4))
                if row['page_last_updated'] is not None:
                    self.assertLessEqual(date.fromisoformat(row['page_last_updated']), date(2026, 10, 4))
                for key in ('requested_url', 'resolved_url'):
                    url = urlsplit(row[key])
                    self.assertEqual((url.scheme, url.netloc), ('https', 'docs.x.ai'))
                self.assertIsNone(row['source_revision'])
                self.assertIn('No immutable source revision', row['revision_status'])
                self.assertTrue(row['section'])
                self.assertTrue(row['facts'])
                self.assertTrue(row['uncertainties'])
                self.assertIn('no service', row['observation_scope'])
        self.assertTrue(SOURCE_RECORD['limitations'])
        self.assertTrue(any('conflict' in s.lower() for s in SOURCES['xai-retirement']['uncertainties']))

    def test_all_vendor_claims_reference_captured_primary_sources(self):
        for name, row in KNOWLEDGE['models'].items():
            with self.subTest(model=name):
                self.assertTrue(row['source_ids'])
                self.assertLessEqual(set(row['source_ids']), SOURCES.keys())
                for key in ('surface_source', 'effort_source'):
                    if row[key] is not None:
                        self.assertIn(row[key], row['source_ids'])
                if row['effort_values'] is None:
                    self.assertIsNone(row['effort_source'])
                for entry in row['documented_defaults'].values():
                    self.assertIn(entry['source'], row['source_ids'])
                    self.assertEqual(entry['scope'], 'xai-reasoning-guide')
        for exclusion in KNOWLEDGE['excluded_controls']:
            self.assertLessEqual(set(exclusion['source_ids']), SOURCES.keys())
            self.assertTrue(exclusion['rule'])
        for case in CASES:
            self.assertLessEqual(set(case['source_ids']), SOURCES.keys(), case['id'])
            if case['category'] in ('known_identity', 'documented_capability',
                                    'known_unsupported_combination', 'alias'):
                self.assertTrue(case['source_ids'], case['id'])

    def test_reviewed_name_set_is_exact_and_each_reasoning_row_has_both_outcomes(self):
        self.assertEqual(set(KNOWLEDGE['models']), {'grok-4.7', 'grok-4.6', 'grok-4.5',
            'grok-4.20-multi-agent', 'grok-3', 'grok-4-0709', 'grok-code-fast-1'})
        self.assertEqual(KNOWLEDGE['match_policy'], 'exact-case-sensitive-identifier-only')
        self.assertEqual(KNOWLEDGE['alias_resolution'], 'none')
        self.assertEqual(KNOWLEDGE['model_pin_scope'], 'reviewed-name-not-immutable-service-target')
        for name, row in KNOWLEDGE['models'].items():
            self.assertIsNotNone(re.fullmatch(PROFILE['model_pattern'], name, re.ASCII))
            relevant = [c for c in CASES if c['raw_spec'] == name or
                        (type(c['raw_spec']) is str and '"model":"' + name + '"' in c['raw_spec'])]
            self.assertTrue(any(c['accepted'] for c in relevant), name)
            if not row['symbolic']:
                self.assertTrue(any(not c['accepted'] for c in relevant), name)

    def test_bare_and_object_keep_exact_raw_case_and_escapes(self):
        bare = description(' \r\ngrok-4.7\t')
        structured = description('{"model":"grok-4.\\u0037"}')
        self.assertEqual(bare['requested'], structured['requested'])
        self.assertEqual((bare['form'], structured['form']), ('bare', 'object'))
        self.assertNotEqual(bare['raw_spec'], structured['raw_spec'])
        self.assertEqual(description('GROK-4.7')['capability_check']['model_status'], 'unknown')
        escaped = '{"reasoning_\\u0065ffort":"high", "surface":"responses", "model":"grok-4.7"}'
        self.assertEqual(description(escaped)['requested'], json.loads(spec(surface='responses', reasoning_effort='high')))
        self.assertEqual(description(escaped)['raw_spec'], escaped)

    def test_raw_guards_types_codepoints_and_utf8_byte_limit(self):
        class StringSubclass(str):
            pass
        for raw in (None, True, 0, 2.3, [], {}, b'grok', StringSubclass('grok-4.7')):
            self.assert_code(raw, 'spec_type')
        for raw in ('m\x00', 'm\ud800', 'm\udfff'):
            self.assert_code(raw, 'spec_unicode')
        raw = ' ' * (16384 - len('grok-4.7')) + 'grok-4.7'
        self.assertEqual(description(raw)['raw_spec'], raw)
        self.assert_code(raw + ' ', 'spec_too_large')
        self.assert_code('m' + 'é' * 8192, 'spec_too_large')
        self.assert_code('m' + 'é' * 8191, 'model_identifier')
        self.assert_code('m' * 17000 + '\x00', 'spec_unicode')

    def test_only_ascii_outer_whitespace_is_ignored(self):
        for char in ' \t\r\n':
            self.assertEqual(description(char + 'grok-4.7' + char)['requested']['model'], 'grok-4.7')
        for char in ('\u00a0', '\ufeff', '\u200b', '\u2028', '\v', '\f'):
            self.assert_code(char + 'grok-4.7' + char, 'model_identifier')
        for raw in ('', ' \t\r\n'):
            self.assert_code(raw, 'spec_blank')
        self.assert_code(spec(' grok-4.7 '), 'model_identifier')
        self.assert_code('{"model":"grok-4.7",\u00a0"surface":"responses"}', 'invalid_json')

    def test_model_token_alphabet_length_and_no_unicode_normalization(self):
        for model in ('a', 'A_b.1-2', '123-model', 'a' * 256):
            self.assertEqual(description(model)['requested']['model'], model)
        for model in ('a' * 257, 'm/n', 'm:', 'm@x', '-m', 'grok-4.7[1m]',
                      'grök', 'gro\u0308k', 'grоk', 'ｍ', 'm\u202e', 'm\n'):
            self.assert_code(spec(model), 'model_identifier')
        # Exhaust the ASCII alphabet in an interior token position, inside JSON.
        for point in range(128):
            char = chr(point)
            with self.subTest(point=point):
                if char.isalnum() or char in '._-':
                    self.assertEqual(description(spec('a' + char + 'b'))['requested']['model'], 'a' + char + 'b')
                else:
                    self.assert_code(spec('a' + char + 'b'), 'model_identifier')

    def test_scalar_routing_is_unambiguous_and_nonfinite_always_invalid(self):
        for raw in ('null', 'true', 'false', '0', '-12', '1.2', '1e3', '[]', '"grok"'):
            self.assert_code(raw, 'object_required')
        for raw in ('NaN', 'Infinity', '-Infinity', '1e9999'):
            self.assert_code(raw, 'invalid_json')
        for model in ('null', 'true', '123', '1.2', '01'):
            self.assertEqual(description(spec(model))['requested']['model'], model)
        self.assertEqual(description('01')['form'], 'bare')
        self.assertEqual(description('123-model')['form'], 'bare')
        for raw in ('{', '{"model":"m",}', '{"model":"m"}{}', "{'model':'m'}"):
            self.assert_code(raw, 'invalid_json')

    def test_decoded_duplicate_keys_reject_at_every_depth_before_semantics(self):
        for raw in ('{"model":"m","model":"m"}', '{"model":"m","m\\u006fdel":"n"}',
                    '{"model":"m","surface":"responses","surface":"responses"}',
                    '{"model":"m","unknown":{"x":1,"x":2}}',
                    '{"model":[{"x":1,"x":2}]}',
                    '{"model":"m","max_tokens":1,"max_tokens":1}'):
            self.assert_code(raw, 'duplicate_option')
        for value in ('NaN', 'Infinity', '-Infinity', '1e9999'):
            self.assert_code('{"model":"m","unknown":' + value + '}', 'invalid_json')

    def test_depth_limits_quotes_escapes_and_ambient_integer_limit(self):
        self.assert_code('[' * 16 + '0' + ']' * 16, 'object_required')
        self.assert_code('[' * 17 + '0' + ']' * 17, 'invalid_json')
        self.assert_code('[' * 2000 + '0' + ']' * 2000, 'invalid_json')
        self.assert_code(spec(unknown='[' * 100), 'unknown_option')
        self.assert_code(spec(unknown='\\"[' * 100), 'unknown_option')
        for sign in ('', '-'):
            self.assert_code('{"model":"m","surface":"responses","max_output_tokens":' +
                             sign + '9' * 8000 + '}', 'token_range')
        self.assert_code('9' * 8000, 'object_required')

    def test_controls_require_explicit_surface_with_no_default_transport(self):
        for opts in ({'reasoning_effort':'high'}, {'max_tokens':1}, {'max_output_tokens':1}):
            self.assert_code(spec(**opts), 'surface_required')
        bare = description()
        explicit = description(spec(surface='responses'))
        self.assertNotIn('surface', bare['requested'])
        self.assertEqual(bare['capability_check']['surface_status'], 'unspecified')
        self.assertEqual(explicit['requested']['surface'], 'responses')
        self.assertEqual(explicit['capability_check']['documented_options'], ['surface'])
        self.assertNotIn('surface', explicit['omitted'])

    def test_omission_is_not_explicit_default_or_disabled_reasoning(self):
        omitted = description(spec(surface='responses'))
        explicit = description(spec(surface='responses', reasoning_effort='high'))
        self.assertNotIn('reasoning_effort', omitted['requested'])
        self.assertIn('reasoning_effort', omitted['omitted'])
        self.assertEqual(explicit['requested']['reasoning_effort'], 'high')
        self.assertNotIn('reasoning_effort', explicit['omitted'])
        self.assertEqual(omitted['documented_defaults'], explicit['documented_defaults'])
        self.assertEqual(omitted['documented_defaults']['reasoning_effort'],
                         {'value':'high', 'scope':'xai-reasoning-guide', 'source':'xai-reasoning'})
        for model in ('grok-4.7', 'grok-4.6', 'grok-4.5', 'grok-4.20-multi-agent'):
            self.assert_code(spec(model, surface='responses', reasoning_effort='none'), 'unsupported_effort')
        self.assertEqual(description('grok-4.20-multi-agent')['documented_defaults'], {})

    def test_documented_effort_scales_reject_coercion_without_clamping(self):
        for model in ('grok-4.7', 'grok-4.6'):
            for effort in ('low', 'medium', 'high', 'xhigh'):
                value = description(spec(model, surface='responses', reasoning_effort=effort))
                self.assertEqual(value['requested']['reasoning_effort'], effort)
                self.assertEqual(value['capability_check']['effort_semantics'], 'reasoning-depth')
                self.assertEqual(value['capability_check']['unverified_options'], [])
        for surface in ('responses', 'chat-completions'):
            for config in ({}, {'unknown_model_policy':'reject'}):
                self.assert_code(spec('grok-4.5', surface=surface, reasoning_effort='xhigh'),
                                 'unsupported_effort', config)
        for effort in ('low', 'medium', 'high'):
            self.assertEqual(description(spec('grok-4.5', surface='responses', reasoning_effort=effort))
                             ['requested']['reasoning_effort'], effort)

    def test_multi_agent_effort_is_not_reasoning_depth_and_chat_is_unsupported(self):
        for effort in ('low', 'medium', 'high', 'xhigh'):
            raw = spec('grok-4.20-multi-agent', surface='responses', reasoning_effort=effort)
            value = description(raw)
            self.assertEqual(value['requested']['reasoning_effort'], effort)
            self.assertEqual(value['capability_check']['effort_semantics'], 'agent-count')
            self.assertEqual(value['documented_defaults'], {})
        self.assert_code(spec('grok-4.20-multi-agent', surface='chat-completions'), 'unsupported_surface')
        self.assert_code(spec('grok-4.20-multi-agent', surface='chat-completions', max_tokens=10),
                         'unsupported_surface')
        self.assert_code(spec('grok-4.20-multi-agent', surface='responses', max_tokens=10),
                         'wrong_surface_option')
        self.assert_code(spec('grok-4.20-multi-agent', surface='responses', agent_count=4), 'unknown_option')

    def test_unknown_surface_evidence_is_distinct_from_explicitly_unsupported(self):
        self.assertIsNone(KNOWLEDGE['models']['grok-4.7']['surfaces']['chat-completions'])
        self.assertIs(KNOWLEDGE['models']['grok-4.20-multi-agent']['surfaces']['chat-completions'], False)
        result = interpret_spec(spec(surface='chat-completions', reasoning_effort='high'), config={})
        self.assertEqual(result.diagnostic_codes, ('grok.unverified_capabilities',))
        check = result.description['capability_check']
        self.assertEqual(check['surface_status'], 'unverified')
        self.assertEqual(check['documented_options'], [])
        self.assertEqual(check['unverified_options'], ['surface', 'reasoning_effort'])

    def test_token_fields_are_surface_specific_exact_integers_with_unverified_limits(self):
        for key, surface in (('max_output_tokens','responses'), ('max_tokens','chat-completions')):
            for count in (1, 512, 2147483647):
                value = description(spec(surface=surface, **{key:count}))
                self.assertEqual(value['requested'][key], count)
                self.assertIn(key, value['capability_check']['unverified_options'])
                self.assertNotIn(key, value['capability_check']['documented_options'])
            for count in (True, False, None, [], {}, '1', 1.0):
                self.assert_code(spec(surface=surface, **{key:count}), 'option_type')
            for count in (-1, 0, 2147483648):
                self.assert_code(spec(surface=surface, **{key:count}), 'token_range')
            self.assert_code('{"model":"m","surface":"' + surface + '","' + key + '":1e0}', 'option_type')
            wrong = 'chat-completions' if surface == 'responses' else 'responses'
            self.assert_code(spec(surface=wrong, **{key:1}), 'wrong_surface_option')
            self.assert_code(spec(surface=surface, max_tokens=1, max_output_tokens=1), 'wrong_surface_option')
        # A max_tokens exclusion is not evidence about max_output_tokens.
        value = description(spec('grok-4.20-multi-agent', surface='responses', max_output_tokens=1))
        self.assertEqual(value['capability_check']['unverified_options'], ['max_output_tokens'])

    def test_unknown_name_policy_no_family_date_or_alias_inference(self):
        for model in ('grok-future-2099', 'grok-4.7-latest', 'grok-4.7-20991004',
                      'GROK-4.7', 'grok-3-mini', 'grok-4.5-new', 'a'):
            raw = spec(model, surface='responses', reasoning_effort='none')
            result = interpret_spec(raw, config={})
            check = result.description['capability_check']
            self.assertEqual(check['model_status'], 'unknown')
            self.assertEqual(check['identity_kind'], 'unverified')
            self.assertEqual(check['effort_semantics'], 'unverified')
            self.assertEqual(check['documented_options'], [])
            self.assertEqual(check['unverified_options'], ['surface', 'reasoning_effort'])
            self.assertEqual(result.description['documented_defaults'], {})
            self.assertEqual(result.diagnostic_codes, ('grok.unknown_model', 'grok.unverified_capabilities'))
            self.assert_code(raw, 'unknown_model', {'unknown_model_policy':'reject'})
        self.assert_code(spec('grok-future-2099', surface='responses', reasoning_effort='max'), 'effort_value')

    def test_known_redirects_remain_symbolic_under_strict_policy(self):
        for model in ('grok-3', 'grok-4-0709', 'grok-code-fast-1'):
            raw = spec(model, surface='responses', reasoning_effort='none')
            result = interpret_spec(raw, config={'unknown_model_policy':'reject'})
            self.assertEqual(result.diagnostic_codes, ('grok.symbolic_model', 'grok.unverified_capabilities'))
            self.assertEqual(result.description['requested']['model'], model)
            self.assertEqual(result.description['documented_defaults'], {})
            check = result.description['capability_check']
            self.assertEqual((check['model_status'], check['identity_kind']), ('known', 'redirect-alias'))
            self.assertEqual(check['documented_options'], [])
            self.assertIs(check['alias_resolved'], False)
            self.assertNotIn('target', check)

    def test_excluded_controls_never_silently_drop_even_false_zero_or_null(self):
        for exclusion in KNOWLEDGE['excluded_controls']:
            for key in exclusion['keys']:
                for value in (False, 0, None, 'value'):
                    self.assert_code(spec(**{key:value}), 'unknown_option')
        for key in ('MODEL', 'unknown_model_policy', 'effortLevel', 'reasoning_effort '):
            self.assert_code(spec(**{key:'value'}), 'unknown_option')
        for effort in ('auto', 'default', 'off', 'minimal', 'max', 'HIGH', ' high', 'high '):
            self.assert_code(spec(surface='responses', reasoning_effort=effort), 'effort_value')

    def test_configuration_is_explicit_mapping_no_ambient_defaults(self):
        config = MappingProxyType({'unknown_model_policy':'warn'})
        self.assertEqual(description(config=config), description(config={}))
        for config in (None, True, [], 'warn'):
            with self.assertRaises(ContractViolation) as caught:
                interpret_spec('grok-4.7', config=config)
            self.assertEqual((caught.exception.kind, caught.exception.code), ('provider_config','grok.config_type'))
        self.assert_code('grok-4.7', 'unknown_config', {1:'warn'}, 'provider_config')
        self.assert_code('grok-4.7', 'unknown_config', {'surface':'responses'}, 'provider_config')
        self.assert_code('grok-4.7', 'config_value', {'unknown_model_policy':'WARN'}, 'provider_config')

    def test_rejection_precedence_has_no_partial_success(self):
        self.assert_code('{', 'unknown_config', {'model':'m'}, 'provider_config')
        self.assert_code('{"surprise":1}', 'missing_model')
        self.assert_code('{"model":2,"surprise":1}', 'unknown_option')
        self.assert_code(spec('bad/name', surface=7), 'option_type')
        self.assert_code(spec(surface='wrong', reasoning_effort='wrong'), 'surface_value')
        self.assert_code(spec(reasoning_effort='bad', max_tokens=0), 'effort_value')
        self.assert_code(spec(max_tokens=0), 'token_range')
        self.assert_code(spec('future', reasoning_effort='high'), 'surface_required', {'unknown_model_policy':'reject'})
        self.assert_code(spec('future', surface='responses', max_tokens=1), 'wrong_surface_option', {'unknown_model_policy':'reject'})
        self.assert_code(spec('grok-4.20-multi-agent', surface='chat-completions', reasoning_effort='none'),
                         'unsupported_surface')

    def test_native_input_markers_match_actual_host_structural_validation(self):
        for case in CASES:
            try:
                validate_model_override({'provider':'grok', 'spec':case['raw_spec']})
                valid = True
            except TaskError:
                valid = False
            self.assertEqual(valid, case['native_input_valid'], case['id'])
            if case['accepted']:
                self.assertTrue(valid, case['id'])

    def test_results_and_inputs_are_detached_and_deterministic(self):
        before_cases, before_table = deepcopy(CASES), deepcopy(KNOWLEDGE)
        for case in CASES:
            if not case['accepted']:
                continue
            first = interpret_spec(case['raw_spec'], config=case['config'])
            second = interpret_spec(case['raw_spec'], config=case['config'])
            self.assertEqual(first, second)
            first.description['requested']['model'] = 'changed'
            first.description['documented_defaults'].clear()
            first.description['omitted'].clear()
            first.description['capability_check']['documented_options'].clear()
            self.assertEqual(second.description, case['expected']['description'])
        self.assertEqual(CASES, before_cases)
        self.assertEqual(KNOWLEDGE, before_table)

    def test_interpretation_does_not_read_environment_files_processes_or_network(self):
        def denied(*args, **kwargs):
            raise AssertionError('unexpected I/O or environment lookup')
        class ForbiddenEnvironment(Mapping):
            def __getitem__(self, key): return denied()
            def __iter__(self): return denied()
            def __len__(self): return denied()
        with ExitStack() as stack:
            for target in ('builtins.open', 'os.open', 'os.getenv', 'pathlib.Path.read_text',
                           'pathlib.Path.read_bytes', 'pathlib.Path.home', 'subprocess.Popen', 'socket.socket'):
                stack.enter_context(patch(target, side_effect=denied))
            stack.enter_context(patch('os.environ', ForbiddenEnvironment()))
            for case in CASES:
                with self.subTest(case=case['id']):
                    if case['accepted']:
                        result = interpret_spec(case['raw_spec'], config=case['config'])
                        self.assertEqual(result.description, case['expected']['description'])
                    else:
                        with self.assertRaises(ContractViolation):
                            interpret_spec(case['raw_spec'], config=case['config'])

    def test_accepted_descriptions_fit_the_actual_public_sdk_boundary(self):
        for case in CASES:
            if not case['accepted']:
                continue
            result = interpret_spec(case['raw_spec'], config=case['config'])
            diagnostics = tuple(Diagnostic(code, 'Offline request evidence only.', 'warning')
                                for code in result.diagnostic_codes)
            resolution = result_from_plugin({'provider':'grok', 'spec':case['raw_spec']}, IDENTITY,
                                           ModelSpecResult(result.description, diagnostics))
            self.assertEqual(resolution.status, 'valid', case['id'])
            envelope = resolution.to_dict()
            self.assertEqual(envelope['model_override'], {'provider':'grok', 'spec':case['raw_spec']})
            data = envelope['model_resolution']
            self.assertEqual(data['description'], case['expected']['description'])
            self.assertEqual([d['code'] for d in data['diagnostics']], case['expected']['diagnostic_codes'])
            self.assertEqual(json.loads(json.dumps(data, allow_nan=False)), data)
            for diagnostic in data['diagnostics']:
                self.assertEqual(set(diagnostic), {'code', 'message', 'severity'})
                self.assertEqual(diagnostic['severity'], 'warning')
                self.assertTrue(diagnostic['message'])

    def test_model_and_config_errors_map_to_distinct_host_outcomes(self):
        request = {'provider':'grok', 'spec':'grok-4.7'}
        for error_type, status, reason in ((InvalidModelSpecError,'invalid','invalid_model_spec'),
                                          (InvalidProviderConfigError,'plugin_error','invalid_provider_config')):
            result = result_from_exception(request, IDENTITY, error_type('Rejected by contract.',
                diagnostics=(Diagnostic('grok.unknown_model', 'Evidence not established.', 'error'),)))
            self.assertEqual((result.status, result.reason), (status, reason))

    def test_schema_is_closed_at_every_object_level(self):
        for path in ((), ('requested',), ('documented_defaults',),
                     ('documented_defaults','reasoning_effort'), ('capability_check',)):
            value = description()
            obj = value
            for part in path:
                obj = obj[part]
            obj['command'] = 'never execute'
            with self.subTest(path=path), self.assertRaises(DescriptionViolation):
                validate_description(value)

    def test_schema_requires_all_envelope_and_evidence_fields(self):
        base = description()
        for path in ((), ('requested',), ('capability_check',), ('documented_defaults','reasoning_effort')):
            obj = base
            for part in path:
                obj = obj[part]
            for key in obj:
                value = deepcopy(base)
                target = value
                for part in path:
                    target = target[part]
                del target[key]
                with self.subTest(path=path, key=key), self.assertRaises(DescriptionViolation):
                    validate_description(value)

    def test_proof_flags_are_literal_false_not_falsy_values(self):
        for key in ('service_verified', 'effective_defaults_resolved', 'alias_resolved'):
            for invalid in (True, 0, 1, 'false', None):
                value = description()
                value['capability_check'][key] = invalid
                with self.subTest(key=key, invalid=invalid), self.assertRaises(DescriptionViolation):
                    validate_description(value)

    def test_shape_does_not_substitute_for_raw_utf8_and_presence_checks(self):
        value = description()
        value['raw_spec'] = 'm' + 'é' * 8192
        _schema_check(value, DESCRIPTION_SCHEMA)
        with self.assertRaises(DescriptionViolation):
            validate_description(value)
        for raw in ('m\x00', 'm\ud800', 'm\udfff'):
            value['raw_spec'] = raw
            with self.assertRaises(DescriptionViolation):
                validate_description(value)
        value = description()
        value['requested']['model'] += '\n'
        with self.assertRaises(DescriptionViolation):
            _schema_check(value, DESCRIPTION_SCHEMA)
        for wrong in (True, 1.0, '1'):
            value = description()
            value['requested']['max_output_tokens'] = wrong
            with self.assertRaises(DescriptionViolation):
                _schema_check(value, DESCRIPTION_SCHEMA)

    def test_relational_checks_reject_rewritten_raw_defaults_and_partitions(self):
        raw = spec(surface='responses', reasoning_effort='high', max_output_tokens=10)
        mutations = [lambda v: v.update(form='bare'), lambda v: v.update(raw_spec='grok-3'),
            lambda v: v['requested'].update(reasoning_effort='medium'),
            lambda v: v['omitted'].append('reasoning_effort'),
            lambda v: v['capability_check']['unverified_options'].clear(),
            lambda v: v['capability_check']['documented_options'].append('max_output_tokens'),
            lambda v: v['capability_check']['documented_options'].reverse(),
            lambda v: v['capability_check'].update(revision='invented'),
            lambda v: v['capability_check'].update(model_status='unknown'),
            lambda v: v['capability_check'].update(effort_semantics='agent-count'),
            lambda v: v['documented_defaults']['reasoning_effort'].update(value='low')]
        for mutate in mutations:
            value = description(raw)
            mutate(value)
            with self.assertRaises(DescriptionViolation):
                validate_description(value)
        value = description()
        value['omitted'].reverse()
        with self.assertRaises(DescriptionViolation):
            validate_description(value)
        value = description()
        value['requested']['reasoning_effort'] = 'high'
        with self.assertRaises(DescriptionViolation):
            validate_description(value)

    def test_unknown_and_symbolic_descriptions_cannot_claim_resolved_capabilities(self):
        for model in ('grok-3', 'grok-future-2099'):
            for mutate in (lambda v: v['capability_check'].update(identity_kind='documented-name'),
                           lambda v: v['documented_defaults'].update(description()['documented_defaults']),
                           lambda v: v['capability_check'].update(documented_options=['surface', 'reasoning_effort'],
                                                                 unverified_options=[])):
                value = description(spec(model, surface='responses', reasoning_effort='high'))
                mutate(value)
                with self.assertRaises(DescriptionViolation):
                    validate_description(value)

    def test_shape_valid_known_unsupported_requests_fail_relational_validation(self):
        for model, options in (('grok-4.5', {'surface':'responses', 'reasoning_effort':'xhigh'}),
                               ('grok-4.20-multi-agent', {'surface':'chat-completions'}),
                               ('grok-4.7', {'reasoning_effort':'high'}),
                               ('grok-4.7', {'surface':'responses', 'max_tokens':1})):
            value = description(model)
            value.update(raw_spec=spec(model, **options), form='object')
            value['requested'].update(options)
            value['omitted'] = [k for k in OPTION_ORDER if k not in options]
            _schema_check(value, DESCRIPTION_SCHEMA)
            with self.assertRaises(DescriptionViolation):
                validate_description(value)

    def test_schema_checker_fails_closed_including_unused_branches(self):
        for schema in ({'type':'object', 'unsupported':True},
                       {'oneOf':[{'type':'object'}]},
                       {'type':'object', 'properties':{'absent':{'unsupported':True}}},
                       {'not':{'type':'integer'}}):
            with self.assertRaisesRegex(DescriptionViolation, 'unsupported schema keyword'):
                _schema_check({}, schema)

    def test_normative_document_links_examples_and_source_references(self):
        document = (ROOT / 'docs' / 'PROVIDER-GROK-GRAMMAR.md').read_text(encoding='utf-8')
        for target in re.findall(r'\]\(([^)#]+)(?:#[^)]*)?\)', document):
            if '://' not in target:
                self.assertTrue((ROOT / 'docs' / target).is_file(), target)
        blocks = re.findall(r'```json\n(.*?)\n```', document, flags=re.DOTALL)
        descriptions = [json.loads(block) for block in blocks if '"schema":' in block]
        self.assertEqual(len(descriptions), 1)
        for value in descriptions:
            validate_description(value)
            self.assertEqual(description(value['raw_spec']), value)
        for block in blocks:
            if '"schema":' not in block:
                validate_description(description(block))
        for source in SOURCES.values():
            self.assertIn(source['resolved_url'], document)
        self.assertIn('docs/PROVIDER-GROK-GRAMMAR.md', (ROOT / 'README.md').read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
