"""18.01 executable specification, independently authored corpus, no plugin.

Subtests replay raw fixture entries; they are not extra unittest case counts.
Actual Claude plugin/worker and installed qualifications are separate tasks.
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

import claude_grammar_contract as reference
from claude_grammar_contract import (
    ContractViolation, DESCRIPTION_SCHEMA, DescriptionViolation, FIXTURES,
    KNOWLEDGE, OPTION_ORDER, PATH_ORDER, PROFILE, _schema_check,
    interpret_spec, validate_description,
)
from queuetie.errors import TaskError
from queuetie.model_overrides import validate_model_override
from queuetie.provider_api import Diagnostic, InvalidModelSpecError, InvalidProviderConfigError, ModelSpecResult
from queuetie.provider_contract import PluginIdentity
from queuetie.provider_results import result_from_exception, result_from_plugin

ROOT = Path(__file__).resolve().parents[1]
CORPUS = json.loads((FIXTURES / 'cases.json').read_text(encoding='utf-8'))
CASES = CORPUS['cases']
SOURCE_RECORD = json.loads((FIXTURES / 'sources.json').read_text(encoding='utf-8'))
SOURCES = {row['id']: row for row in SOURCE_RECORD['sources']}
IDENTITY = PluginIdentity(1, 'claude', 'contract-fixture-1', PROFILE['description_schema'])


def spec(model='claude-opus-4-6', **options):
    return json.dumps({'model': model, **options}, ensure_ascii=True, separators=(',', ':'))


def description(raw='claude-opus-4-6', config=None):
    return interpret_spec(raw, config={} if config is None else config).description


class ClaudeGrammarContractTests(unittest.TestCase):
    def assert_code(self, raw, code, config=None, kind='model_spec'):
        with self.assertRaises(ContractViolation) as caught:
            interpret_spec(raw, config={} if config is None else config)
        self.assertEqual(caught.exception.code, 'claude.' + code)
        self.assertEqual(caught.exception.kind, kind)
        self.assertFalse(hasattr(caught.exception, 'description'))

    def test_fixture_identity_and_required_coverage_categories(self):
        self.assertEqual(PROFILE['owner_task'], '18.01')
        self.assertEqual(PROFILE['provider_id'], 'claude')
        self.assertEqual(PROFILE['provider_api_version'], 1)
        self.assertEqual(PROFILE['grammar_version'], 1)
        self.assertEqual(PROFILE['description_schema'], 'queuetie.claude.model.v1')
        self.assertEqual(PROFILE['runtime_provider_implemented_by'], '18.02')
        self.assertEqual(PROFILE['installed_workflows_owned_by'], '18.03')
        self.assertFalse(hasattr(reference, 'plugin'))
        self.assertFalse(hasattr(reference, 'PLUGIN'))
        for key in ('fixture_schema', 'grammar_version', 'description_schema', 'capability_revision'):
            self.assertEqual(PROFILE[key], CORPUS[key])
        self.assertEqual(KNOWLEDGE['revision'], PROFILE['capability_revision'])
        self.assertEqual(SOURCE_RECORD['review_revision'], KNOWLEDGE['revision'])
        self.assertEqual(DESCRIPTION_SCHEMA['$id'], 'urn:queuetie:claude:model:v1')
        self.assertEqual(len(CASES), 366)
        self.assertEqual(sum(case['accepted'] for case in CASES), 131)
        self.assertEqual(len({case['id'] for case in CASES}), len(CASES))
        self.assertLessEqual({'omitted', 'explicit_default', 'alias', 'malformed',
            'duplicate', 'whitespace_unicode', 'forward_compatible', 'strict_unknown',
            'wrong_type', 'budget', 'boundary', 'known_unsupported_combination',
            'config', 'excluded_option', 'partial_knowledge', 'precedence'},
            {case['category'] for case in CASES})

    def test_all_raw_corpus_expectations_and_complete_positive_descriptions(self):
        for case in CASES:
            with self.subTest(case=case['id']):
                if case['accepted']:
                    result = interpret_spec(case['raw_spec'], config=case['config'])
                    self.assertEqual(result.description, case['expected']['description'])
                    self.assertEqual(list(result.diagnostic_codes), case['expected']['diagnostic_codes'])
                    validate_description(result.description)
                    self.assertEqual(json.loads(json.dumps(result.description, allow_nan=False)), result.description)
                else:
                    with self.assertRaises(ContractViolation) as caught:
                        interpret_spec(case['raw_spec'], config=case['config'])
                    self.assertEqual(caught.exception.code, case['expected']['code'])
                    self.assertEqual(caught.exception.kind, case['expected']['error_kind'])

    def test_every_declared_error_and_warning_code_has_a_fixture(self):
        model = {c['expected']['code'] for c in CASES if not c['accepted'] and c['expected']['error_kind'] == 'model_spec'}
        config = {c['expected']['code'] for c in CASES if not c['accepted'] and c['expected']['error_kind'] == 'provider_config'}
        warnings = {d for c in CASES if c['accepted'] for d in c['expected']['diagnostic_codes']}
        self.assertEqual(model, set(PROFILE['model_error_codes']))
        self.assertEqual(config, set(PROFILE['config_error_codes']))
        self.assertEqual(warnings, set(PROFILE['warning_codes']))

    def test_source_provenance_is_primary_dated_and_not_an_invented_revision(self):
        self.assertEqual(len(SOURCES), len(SOURCE_RECORD['sources']))
        for row in SOURCES.values():
            with self.subTest(source=row['id']):
                self.assertEqual(date.fromisoformat(row['retrieved_on_utc']), date(2026, 9, 29))
                for key in ('requested_url', 'resolved_url'):
                    parsed = urlsplit(row[key])
                    self.assertEqual(parsed.scheme, 'https')
                    self.assertIn(parsed.netloc, ('code.claude.com', 'platform.claude.com'))
                self.assertIsNone(row['source_revision'])
                self.assertIn('No immutable source revision', row['revision_status'])
                self.assertTrue(row['section'])
                self.assertTrue(row['facts'])
                self.assertIn('no service', row['observation_scope'])
        self.assertEqual(SOURCES['api-thinking-steering']['resolved_url'],
                         'https://platform.claude.com/docs/en/build-with-claude/thinking-steering-and-cost')
        self.assertTrue(SOURCE_RECORD['limitations'])

    def test_all_provider_claims_have_local_primary_source_references(self):
        for name, row in KNOWLEDGE['models'].items():
            with self.subTest(model=name):
                self.assertTrue(row['source_ids'])
                self.assertLessEqual(set(row['source_ids']), SOURCES.keys())
                for vocabulary, source in (('effort_values', 'effort_source'), ('thinking_types', 'thinking_source')):
                    if row[vocabulary] is None:
                        self.assertIsNone(row[source])
                    else:
                        self.assertIn(row[source], row['source_ids'])
                for record in row['documented_defaults'].values():
                    self.assertIn(record['source'], row['source_ids'])
                    self.assertEqual(record['scope'], 'claude-api')
                for rule in row['forbidden_combinations']:
                    self.assertIn(rule['source'], row['source_ids'])
        for case in CASES:
            self.assertLessEqual(set(case['source_ids']), SOURCES.keys(), case['id'])
            if case['category'] in ('known_identity', 'documented_capability', 'known_unsupported_combination', 'alias'):
                self.assertTrue(case['source_ids'], case['id'])

    def test_all_reviewed_snapshots_have_positive_and_negative_control_examples(self):
        self.assertEqual(len(KNOWLEDGE['models']), 19)
        for name, row in KNOWLEDGE['models'].items():
            self.assertIsNotNone(re.fullmatch(PROFILE['model_pattern'], name, re.ASCII))
            if row['symbolic']:
                continue
            relevant = [case for case in CASES if case['raw_spec'] == name or
                        (type(case['raw_spec']) is str and '"model":"' + name + '"' in case['raw_spec'])]
            self.assertTrue(any(case['accepted'] for case in relevant), name)
            self.assertTrue(any(not case['accepted'] for case in relevant), name)
        self.assertEqual(KNOWLEDGE['match_policy'], 'exact-case-sensitive-identifier-only')
        self.assertEqual(KNOWLEDGE['alias_resolution'], 'none')

    def test_null_unknown_and_empty_unsupported_capabilities_are_distinct(self):
        self.assertIsNone(KNOWLEDGE['models']['haiku']['effort_values'])
        self.assertEqual(KNOWLEDGE['models']['claude-haiku-4-5-20251001']['effort_values'], [])
        self.assertEqual(description(spec('haiku', effort='max'))['capability_check']['unverified_options'], ['effort'])
        self.assert_code(spec('claude-haiku-4-5-20251001', effort='max'), 'unsupported_effort')

    def test_bare_and_object_keep_raw_spelling_without_normalization(self):
        bare = description(' \r\nclaude-opus-4-6\t')
        structured = description('{"model":"claude-opus-4-\\u0036"}')
        self.assertEqual(bare['requested'], structured['requested'])
        self.assertEqual((bare['form'], structured['form']), ('bare', 'object'))
        self.assertNotEqual(bare['raw_spec'], structured['raw_spec'])
        self.assertEqual(description('CLAUDE-OPUS-4-6')['capability_check']['model_status'], 'unknown')

    def test_raw_guard_types_nul_surrogates_and_utf8_byte_bounds(self):
        for raw in (None, True, 0, 2.3, [], {}, b'claude'):
            self.assert_code(raw, 'spec_type')
        for raw in ('m\x00', 'm\ud800', 'm\udfff'):
            self.assert_code(raw, 'spec_unicode')
        prefix = spec()
        raw = prefix + ' ' * (16384 - len(prefix))
        self.assertEqual(description(raw)['raw_spec'], raw)
        self.assert_code(raw + ' ', 'spec_size')
        self.assert_code('m' + 'é' * 8192, 'spec_size')
        self.assert_code('m' + 'é' * 8191, 'model_identifier')

    def test_only_json_ascii_outer_whitespace_is_ignored(self):
        for char in ' \t\r\n':
            self.assertEqual(description(char + 'opus' + char)['requested']['model'], 'opus')
        for char in ('\u00a0', '\ufeff', '\u200b', '\u2028', '\v', '\f'):
            self.assert_code(char + 'opus' + char, 'model_identifier')
        for raw in ('', ' \t\r\n'):
            self.assert_code(raw, 'spec_blank')
        self.assert_code(spec(' opus '), 'model_identifier')

    def test_model_characters_segments_suffix_case_and_length(self):
        for model in ('a', 'A_b.1-2/c:3@4', '123-model', 'sonnet[1m]', 'claude-sonnet-4-6[1m]', 'a' * 256):
            self.assertEqual(description(model)['requested']['model'], model)
        for model in ('a' * 257, 'm//n', 'm:', 'm/', '/m', '-m', 'm[1M]', 'm[2m]', 'm[1m][1m]',
                      'opüs', 'opu\u0308s', 'оpus', 'ｍ', 'm\u202e', 'm\n', 'm [1m]'):
            self.assert_code(spec(model), 'model_identifier')
        self.assertEqual(description('claude-sonnet-4-6[1m]')['capability_check']['model_status'], 'unknown')
        # Exhaust the ASCII alphabet in an interior model-token position.
        for point in range(128):
            char = chr(point)
            model = 'a' + char + 'b'
            allowed = char.isascii() and (char.isalnum() or char in '._-/:@')
            with self.subTest(point=point):
                if allowed:
                    self.assertEqual(description(spec(model))['requested']['model'], model)
                else:
                    self.assert_code(spec(model), 'model_identifier')

    def test_json_root_scalars_are_reserved_but_model_strings_can_name_them(self):
        for raw in ('null', 'true', 'false', '0', '-12', '1.2', '1e3', '[]', '"opus"'):
            self.assert_code(raw, 'object_required')
        for model in ('null', 'true', '123', '1.2'):
            self.assertEqual(description(spec(model))['requested']['model'], model)
        self.assertEqual(description('123-model')['form'], 'bare')

    def test_decoded_duplicates_reject_everywhere_before_semantic_checks(self):
        for raw in ('{"model":"m","model":"m"}', '{"model":"m","m\\u006fdel":"n"}',
                    '{"model":"m","effort":"high","effort":"low"}',
                    '{"model":"m","thinking":{"type":"adaptive","t\\u0079pe":"disabled"}}',
                    '{"model":"m","unknown":{"a":1,"a":2}}',
                    '{"model":{"x":1,"x":2}}'):
            self.assert_code(raw, 'duplicate_option')

    def test_malformed_json_and_nonfinite_numbers_reject(self):
        for raw in ('{', '{"model":"m",}', '{"model":"m"}{}', '{"model":"m"}//comment',
                    '{"model":NaN}', '{"model":Infinity}', '{"model":-Infinity}',
                    '{"model":1e9999}', 'NaN', 'Infinity', '-Infinity', '{"model":"m\n"}'):
            self.assert_code(raw, 'invalid_json')

    def test_json_depth_and_large_integer_rejections_are_bounded(self):
        self.assertEqual(PROFILE['json_max_depth'], 16)
        self.assert_code('[' * 16 + '0' + ']' * 16, 'object_required')
        self.assert_code('[' * 17 + '0' + ']' * 17, 'invalid_json')
        self.assert_code('[' * 2000 + '0' + ']' * 2000, 'invalid_json')
        raw = '{"model":"claude-opus-4-6","thinking":{"type":"enabled","budget_tokens":' + '9' * 8000 + '}}'
        self.assert_code(raw, 'budget_range')
        self.assert_code('{"model":"m","unknown":"' + '[' * 30 + '"}', 'unknown_option')

    def test_configuration_is_an_explicit_mapping_not_an_account_setting(self):
        self.assertEqual(description('opus', MappingProxyType({})), description('opus'))
        for config in (None, False, 'warn', [], 1):
            with self.assertRaises(ContractViolation) as caught:
                interpret_spec('opus', config=config)
            self.assertEqual((caught.exception.kind, caught.exception.code), ('provider_config', 'claude.config_type'))
        for config in ({'model':'opus'}, {1:'warn'}, {'unknown_model_policy':'WARN'}, {'unknown_model_policy':None}):
            with self.assertRaises(ContractViolation) as caught:
                interpret_spec('opus', config=config)
            self.assertEqual(caught.exception.kind, 'provider_config')

    def test_future_unknowns_warn_or_reject_without_inventing_service_facts(self):
        for model in ('claude-future-2099', 'CLAUDE-OPUS-4-6', 'claude-opus-4-6-20990101',
                      'us.anthropic.claude-sonnet-4-6-v1:0', 'vendor/model:next', 'not-a-real-model'):
            raw = spec(model, effort='max', thinking={'type':'between_tools'})
            result = interpret_spec(raw, config={})
            self.assertEqual(result.description['requested']['model'], model)
            self.assertEqual(result.description['capability_check']['model_status'], 'unknown')
            self.assertEqual(result.description['capability_check']['unverified_options'], ['effort', 'thinking.type'])
            self.assertEqual(result.diagnostic_codes, ('claude.unknown_model', 'claude.unverified_capabilities'))
            self.assert_code(raw, 'unknown_model', {'unknown_model_policy':'reject'})

    def test_all_symbols_preserve_identity_and_do_not_expand_even_in_strict_mode(self):
        for model, row in KNOWLEDGE['models'].items():
            if not row['symbolic']:
                continue
            self.assertIsNone(row['effort_values'])
            self.assertIsNone(row['thinking_types'])
            self.assertEqual(row['documented_defaults'], {})
            raw = spec(model, effort='max', thinking={'type':'enabled','budget_tokens':1024})
            result = interpret_spec(raw, config={'unknown_model_policy':'reject'})
            self.assertEqual(result.description['requested']['model'], model)
            self.assertEqual(result.description['capability_check']['identity_kind'], row['identity_kind'])
            self.assertEqual(result.description['capability_check']['documented_options'], [])
            self.assertEqual(result.description['capability_check']['unverified_options'], list(PATH_ORDER))
            self.assertEqual(result.diagnostic_codes, ('claude.symbolic_model', 'claude.unverified_capabilities'))
        self.assertEqual(description('default')['capability_check']['identity_kind'], 'runtime-default')
        self.assertEqual(description('opusplan')['capability_check']['identity_kind'], 'client-mode')
        self.assertIsNotNone(description('default')['requested'])

    def test_omitted_and_explicit_api_defaults_have_different_presence(self):
        implicit = description()
        explicit = description(spec(effort='high'))
        self.assertEqual(implicit['omitted'], ['effort','thinking'])
        self.assertEqual(explicit['omitted'], ['thinking'])
        self.assertNotIn('effort', implicit['requested'])
        self.assertEqual(explicit['requested']['effort'], 'high')
        self.assertEqual(implicit['documented_defaults'], explicit['documented_defaults'])
        self.assertEqual(description('claude-opus-5-5')['documented_defaults']['effort']['value'], 'medium')
        self.assertEqual(description('claude-sonnet-5-5')['documented_defaults']['effort']['value'], 'high')
        self.assertNotIn('thinking', implicit['documented_defaults'])

    def test_effort_modes_and_manual_budgets_do_not_convert_to_each_other(self):
        for mode in ('adaptive','disabled'):
            value = description(spec(thinking={'type':mode}))
            self.assertEqual(value['requested']['thinking'], {'type':mode})
            self.assertNotIn('effort', value['requested'])
        value = description(spec(thinking={'type':'enabled','budget_tokens':4096}))
        self.assertEqual(value['requested']['thinking'], {'type':'enabled','budget_tokens':4096})
        self.assertEqual(value['capability_check']['documented_options'], ['thinking.type'])
        self.assertEqual(value['capability_check']['unverified_options'], ['thinking.budget_tokens'])
        result = interpret_spec(spec(thinking={'type':'enabled','budget_tokens':4096}), config={})
        self.assertEqual(result.diagnostic_codes, ('claude.unverified_capabilities','claude.deprecated_thinking'))

    def test_budget_integer_lexemes_range_and_conditional_presence(self):
        for budget in (1024, 4096, 9007199254740991):
            value = description(spec(thinking={'type':'enabled','budget_tokens':budget}))
            self.assertEqual(value['requested']['thinking']['budget_tokens'], budget)
            self.assertIn('thinking.budget_tokens', value['capability_check']['unverified_options'])
        for budget in (-1, 0, 1023, 9007199254740992):
            self.assert_code(spec(thinking={'type':'enabled','budget_tokens':budget}), 'budget_range')
        for budget in (True, False, 1024.0, '1024', None, []):
            self.assert_code(spec(thinking={'type':'enabled','budget_tokens':budget}), 'option_type')
        self.assert_code('{"model":"m","thinking":{"type":"enabled","budget_tokens":1.024e3}}', 'option_type')
        self.assert_code(spec(thinking={'type':'enabled'}), 'missing_budget')
        for mode in ('adaptive','disabled','between_tools'):
            self.assert_code(spec(thinking={'type':mode, 'budget_tokens':1024}), 'unexpected_budget')

    def test_known_disallowed_efforts_modes_and_combinations_reject_never_clamp(self):
        for model in ('claude-opus-4-6', 'claude-sonnet-4-6'):
            self.assert_code(spec(model, effort='xhigh'), 'unsupported_effort')
            self.assertEqual(description(spec(model, effort='max'))['requested']['effort'], 'max')
        for model in ('claude-opus-4-7','claude-opus-5','claude-opus-5-5','claude-sonnet-5-5'):
            self.assert_code(spec(model, thinking={'type':'enabled','budget_tokens':4096}), 'unsupported_thinking')
        for model, mode in (('claude-opus-5','disabled'), ('claude-sonnet-5-5','between_tools')):
            for effort in ('xhigh','max'):
                self.assert_code(spec(model, effort=effort, thinking={'type':mode}), 'unsupported_combination')
            self.assertEqual(description(spec(model, effort='high', thinking={'type':mode}))['requested']['effort'], 'high')
            # No omitted effort is resolved, nor is its ambient compatibility promised.
            self.assertNotIn('effort', description(spec(model, thinking={'type':mode}))['requested'])
        self.assert_code(spec('claude-opus-5-5', thinking={'type':'disabled'}), 'unsupported_thinking')
        self.assert_code(spec('claude-sonnet-5-5', thinking={'type':'disabled'}), 'unsupported_thinking')

    def test_unknown_keys_and_known_but_out_of_scope_controls_reject(self):
        for key in ('max_tokens','output_config','effortLevel','reasoning_effort','temperature','system',
                    'api_key','model_provider','permissionMode','alwaysThinkingEnabled','tools','messages'):
            self.assert_code(spec(**{key:'value'}), 'unknown_option')
        for key in ('display','block_binding','enabled','budget'):
            self.assert_code(spec(thinking={'type':'adaptive',key:1}), 'unknown_option')
        for effort in ('auto','default','none','ultracode','HIGH','adaptive'):
            self.assert_code(spec(effort=effort), 'effort_value')

    def test_rejection_precedence_has_no_partial_success(self):
        self.assert_code('{', 'unknown_config', {'model':'m'}, 'provider_config')
        self.assert_code('{"unknown":1}', 'missing_model')
        self.assert_code('{"model":2,"unknown":1}', 'unknown_option')
        self.assert_code(spec('future-2099', effort='auto'), 'effort_value', {'unknown_model_policy':'reject'})
        self.assert_code(spec(effort='xhigh', thinking={'type':'between_tools'}), 'unsupported_effort')
        self.assert_code(spec(thinking={'type':'bad','budget_tokens':False}), 'option_type')

    def test_native_input_markers_match_actual_host_structural_validation(self):
        for case in CASES:
            try:
                validate_model_override({'provider':'claude', 'spec':case['raw_spec']})
                valid = True
            except TaskError:
                valid = False
            self.assertEqual(valid, case['native_input_valid'], case['id'])
            if case['accepted']:
                self.assertTrue(valid, case['id'])

    def test_reference_is_deterministic_with_no_shared_result_or_input_mutation(self):
        before_cases, before_table = deepcopy(CASES), deepcopy(KNOWLEDGE)
        for case in CASES:
            if not case['accepted']:
                continue
            one = interpret_spec(case['raw_spec'], config=case['config'])
            two = interpret_spec(case['raw_spec'], config=case['config'])
            self.assertEqual(one, two)
            one.description['requested']['model'] = 'mutated'
            one.description['requested'].get('thinking', {}).clear()
            one.description['documented_defaults'].clear()
            one.description['capability_check']['documented_options'].clear()
            self.assertEqual(two.description, case['expected']['description'])
        self.assertEqual(CASES, before_cases)
        self.assertEqual(KNOWLEDGE, before_table)

    def test_interpretation_performs_no_environment_settings_file_process_or_network_io(self):
        def denied(*args, **kwargs):
            raise AssertionError('unexpected I/O or environment/settings lookup')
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
                        self.assertEqual(interpret_spec(case['raw_spec'], config=case['config']).description,
                                         case['expected']['description'])
                    else:
                        with self.assertRaises(ContractViolation):
                            interpret_spec(case['raw_spec'], config=case['config'])

    def test_accepted_descriptions_fit_actual_host_sdk_result_boundary(self):
        for case in CASES:
            if not case['accepted']:
                continue
            result = interpret_spec(case['raw_spec'], config=case['config'])
            diagnostics = tuple(Diagnostic(code, 'Offline request evidence only.', 'warning') for code in result.diagnostic_codes)
            resolution = result_from_plugin({'provider':'claude','spec':case['raw_spec']}, IDENTITY,
                                           ModelSpecResult(result.description, diagnostics))
            self.assertEqual(resolution.status, 'valid', case['id'])
            envelope = resolution.to_dict()
            self.assertEqual(envelope['model_override'], {'provider':'claude','spec':case['raw_spec']})
            data = envelope['model_resolution']
            self.assertEqual(data['description'], case['expected']['description'])
            self.assertEqual([d['code'] for d in data['diagnostics']], case['expected']['diagnostic_codes'])
            self.assertEqual(json.loads(json.dumps(data, allow_nan=False)), data)
            for diagnostic in diagnostics:
                self.assertIsNone(diagnostic.start)
                self.assertIsNone(diagnostic.end)
            for diagnostic in data['diagnostics']:
                self.assertEqual(set(diagnostic), {'code', 'message', 'severity'})
                self.assertEqual(diagnostic['severity'], 'warning')
                self.assertTrue(diagnostic['message'])

    def test_model_and_configuration_errors_map_to_distinct_existing_host_outcomes(self):
        request = {'provider':'claude','spec':'opus'}
        for error_type, status, reason in ((InvalidModelSpecError,'invalid','invalid_model_spec'),
                                          (InvalidProviderConfigError,'plugin_error','invalid_provider_config')):
            result = result_from_exception(request, IDENTITY, error_type('Rejected by contract.',
                diagnostics=(Diagnostic('claude.unknown_model','Offline evidence not established.','error'),)))
            self.assertEqual((result.status, result.reason), (status, reason))

    def test_schema_is_closed_at_every_object_level(self):
        for path in ((), ('requested',), ('requested','thinking'), ('documented_defaults',),
                     ('documented_defaults','effort'), ('capability_check',)):
            value = description(spec(thinking={'type':'enabled','budget_tokens':4096}))
            target = value
            for part in path:
                target = target[part]
            target['command'] = 'never execute'
            with self.subTest(path=path), self.assertRaises(DescriptionViolation):
                validate_description(value)

    def test_schema_requires_all_envelope_and_evidence_fields(self):
        base = description(spec(thinking={'type':'enabled','budget_tokens':4096}))
        for path in ((), ('capability_check',), ('documented_defaults','effort')):
            target = base
            for part in path:
                target = target[part]
            for key in target:
                value = deepcopy(base); obj = value
                for part in path:
                    obj = obj[part]
                del obj[key]
                with self.subTest(path=path, key=key), self.assertRaises(DescriptionViolation):
                    validate_description(value)

    def test_schema_proof_flags_require_literal_false_not_zero(self):
        for key in ('service_verified','effective_defaults_resolved','alias_resolved'):
            for invalid in (True, 0, 1, 'false', None):
                value = description(); value['capability_check'][key] = invalid
                with self.subTest(key=key, value=invalid), self.assertRaises(DescriptionViolation):
                    validate_description(value)

    def test_schema_byte_limit_and_surrogates_need_relational_checks(self):
        value = description(); value['raw_spec'] = 'm' + 'é' * 8192
        _schema_check(value, DESCRIPTION_SCHEMA)
        with self.assertRaises(DescriptionViolation):
            validate_description(value)
        for raw in ('m\x00', 'm\ud800', 'm\udfff'):
            value['raw_spec'] = raw
            with self.assertRaises(DescriptionViolation):
                validate_description(value)

    def test_schema_rejects_trailing_newline_and_conditional_thinking_mistakes(self):
        value = description(); value['requested']['model'] += '\n'
        with self.assertRaises(DescriptionViolation):
            _schema_check(value, DESCRIPTION_SCHEMA)
        for thinking in ({'type':'enabled'}, {'type':'enabled','budget_tokens':False},
                         {'type':'enabled','budget_tokens':1024.0}, {'type':'disabled','budget_tokens':1024}):
            value = description(); value['requested']['thinking'] = thinking
            with self.assertRaises(DescriptionViolation):
                _schema_check(value, DESCRIPTION_SCHEMA)

    def test_relational_checks_reject_invented_presence_raw_or_evidence(self):
        raw = spec(effort='high', thinking={'type':'enabled','budget_tokens':4096})
        mutations = [lambda v: v.update(form='bare'), lambda v: v.update(raw_spec='opus'),
            lambda v: v['requested'].update(effort='medium'), lambda v: v['omitted'].append('effort'),
            lambda v: v['capability_check']['unverified_options'].clear(),
            lambda v: v['capability_check']['documented_options'].append('effort'),
            lambda v: v['capability_check'].update(documented_options=list(PATH_ORDER),unverified_options=[]),
            lambda v: v['capability_check'].update(documented_options=['thinking.type','effort']),
            lambda v: v['capability_check'].update(revision='invented'),
            lambda v: v['capability_check'].update(model_status='unknown'),
            lambda v: v['documented_defaults']['effort'].update(value='low')]
        for mutate in mutations:
            value = description(raw); mutate(value)
            with self.assertRaises(DescriptionViolation):
                validate_description(value)
        value = description(); value['omitted'].reverse()
        with self.assertRaises(DescriptionViolation):
            validate_description(value)

    def test_unknown_or_symbolic_description_cannot_claim_resolved_capabilities(self):
        for model in ('opus', 'claude-future-2099'):
            raw = spec(model, effort='high')
            for mutate in (lambda v: v['capability_check'].update(identity_kind='snapshot'),
                           lambda v: v['documented_defaults'].update(description()['documented_defaults']),
                           lambda v: v['capability_check'].update(documented_options=['effort'],unverified_options=[])):
                value = description(raw); mutate(value)
                with self.assertRaises(DescriptionViolation):
                    validate_description(value)

    def test_relational_validator_independently_rejects_known_unsupported_claims(self):
        # Shape alone permits each value; table/combination checking must reject.
        mutations = [('claude-opus-4-6', {'effort':'xhigh'}),
                     ('claude-opus-5-5', {'thinking':{'type':'disabled'}}),
                     ('claude-opus-5', {'effort':'max','thinking':{'type':'disabled'}})]
        for model, options in mutations:
            value = description(model)
            value['raw_spec'] = spec(model, **options); value['form'] = 'object'
            value['requested'].update(options)
            value['omitted'] = [k for k in OPTION_ORDER if k not in options]
            value['capability_check']['documented_options'] = [p for p in PATH_ORDER
                if p == 'effort' and 'effort' in options or p == 'thinking.type' and 'thinking' in options]
            _schema_check(value, DESCRIPTION_SCHEMA)
            with self.assertRaises(DescriptionViolation):
                validate_description(value)

    def test_schema_checker_fails_closed_even_in_an_unused_schema_branch(self):
        for schema in ({'type':'object','unsupported':True},
                       {'oneOf':[{'type':'object'}, {'type':'array','unsupported':True}]},
                       {'type':'object','properties':{'absent':{'unsupported':True}}},
                       {'not':{'unsupported':True}}):
            with self.assertRaisesRegex(DescriptionViolation, 'unsupported schema keyword'):
                _schema_check({}, schema)

    def test_normative_document_links_and_complete_description_example(self):
        document = (ROOT / 'docs' / 'PROVIDER-CLAUDE-GRAMMAR.md').read_text(encoding='utf-8')
        for target in re.findall(r'\]\(([^)#]+)(?:#[^)]*)?\)', document):
            if '://' not in target:
                self.assertTrue((ROOT / 'docs' / target).is_file(), target)
        blocks = re.findall(r'```json\n(.*?)\n```', document, flags=re.DOTALL)
        descriptions = [json.loads(block) for block in blocks if '"schema":' in block]
        self.assertEqual(len(descriptions), 1)
        for value in descriptions:
            validate_description(value)
            self.assertEqual(description(value['raw_spec']), value)
        for source in SOURCES.values():
            self.assertIn(source['resolved_url'], document)


if __name__ == '__main__':
    unittest.main()
