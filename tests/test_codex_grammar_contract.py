"""17.01 grammar/capability/description qualification, independent of a plugin.

No production provider is loaded here. Task 17.02 must replay this exact corpus
through its actual SDK implementation and worker. Subtest counts are not reported
as extra unittest cases.
"""
from collections.abc import Mapping
from contextlib import ExitStack
from copy import deepcopy
from datetime import date
import json
import os
from pathlib import Path
import re
from types import MappingProxyType
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit

from codex_grammar_contract import (
    API_LEVEL_EFFORTS, ContractViolation, DESCRIPTION_SCHEMA, DescriptionViolation, FIXTURES,
    KNOWLEDGE, OPTION_ORDER, PROFILE, _schema_check, effort_evidence, interpret_spec, validate_description,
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
IDENTITY = PluginIdentity(1, 'codex', 'contract-fixture-1', PROFILE['description_schema'])


def spec(model='gpt-5.2-codex', **options):
    return json.dumps({'model': model, **options}, ensure_ascii=True, separators=(',', ':'))


def description(raw='gpt-5.2-codex', config=None):
    return interpret_spec(raw, config={} if config is None else config).description


class CodexGrammarContractTests(unittest.TestCase):
    def assert_code(self, raw, code, config=None, kind='model_spec'):
        with self.assertRaises(ContractViolation) as caught:
            interpret_spec(raw, config={} if config is None else config)
        self.assertEqual(caught.exception.code, 'codex.' + code)
        self.assertEqual(caught.exception.kind, kind)

    def test_fixture_identity_and_schema_versions(self):
        self.assertEqual(PROFILE['owner_task'], '17.01')
        self.assertEqual(PROFILE['provider_id'], 'codex')
        self.assertEqual(PROFILE['provider_api_version'], 1)
        self.assertEqual(PROFILE['grammar_version'], 1)
        self.assertEqual(PROFILE['description_schema'], 'queuetie.codex.model.v1')
        self.assertEqual(CORPUS['description_schema'], PROFILE['description_schema'])
        self.assertEqual(KNOWLEDGE['revision'], CORPUS['capability_revision'])
        self.assertEqual(SOURCE_RECORD['review_revision'], KNOWLEDGE['revision'])
        self.assertEqual(PROFILE['capability_revision'], KNOWLEDGE['revision'])
        self.assertEqual(PROFILE['runtime_provider_implemented_by'], '17.02')
        self.assertEqual(PROFILE['installed_workflows_owned_by'], '17.03')

    def test_corpus_ids_categories_and_expected_failure_vocabulary(self):
        self.assertEqual(len({case['id'] for case in CASES}), len(CASES))
        self.assertGreaterEqual(len(CASES), 200)
        self.assertGreaterEqual(sum(case['accepted'] for case in CASES), 60)
        self.assertLessEqual({'known_identity', 'omitted', 'explicit_default', 'known_unsupported_combination',
            'whitespace_unicode', 'unknown_identity', 'strict_unknown', 'partial_knowledge',
            'malformed', 'wrong_type', 'boundary', 'config', 'forward_compatible', 'excluded_option'},
            {case['category'] for case in CASES})
        codes = set(PROFILE['model_error_codes'] + PROFILE['config_error_codes'])
        for case in CASES:
            self.assertIs(type(case['accepted']), bool)
            if not case['accepted']:
                self.assertIn(case['expected']['code'], codes)
                self.assertIn(case['expected']['error_kind'], ('model_spec', 'provider_config'))

    def test_all_positive_fixtures_match_independent_expected_descriptions(self):
        for case in CASES:
            if case['accepted']:
                with self.subTest(case=case['id']):
                    result = interpret_spec(case['raw_spec'], config=case['config'])
                    self.assertEqual(result.description, case['expected']['description'])
                    self.assertEqual(list(result.diagnostic_codes), case['expected']['diagnostic_codes'])
                    validate_description(result.description)

    def test_all_negative_fixtures_preserve_failure_kind_and_code(self):
        for case in CASES:
            if not case['accepted']:
                with self.subTest(case=case['id']):
                    with self.assertRaises(ContractViolation) as caught:
                        interpret_spec(case['raw_spec'], config=case['config'])
                    self.assertEqual(caught.exception.code, case['expected']['code'])
                    self.assertEqual(caught.exception.kind, case['expected']['error_kind'])

    def test_source_provenance_is_dated_primary_and_not_a_fabricated_revision(self):
        self.assertEqual(len(SOURCES), len(SOURCE_RECORD['sources']))
        self.assertEqual(SOURCE_RECORD['supersedes'], 'codex-capabilities-2026-09-26.1')
        for row in SOURCES.values():
            with self.subTest(source=row['id']):
                date.fromisoformat(row['retrieved_on_utc'])
                self.assertEqual(row['retrieved_on_utc'], '2026-10-17')
                self.assertTrue(row['section'])
                self.assertTrue(row['facts'])
                if row['kind'] == 'client-catalogue':
                    # Review-time local evidence: a named release and observed digest,
                    # never a URL, account check or runtime input.
                    self.assertIsNone(row['requested_url']); self.assertIsNone(row['resolved_url'])
                    self.assertEqual(row['source_revision'], 'codex-cli 0.163.0')
                    self.assertRegex(row['output_sha256'], r'\A[0-9a-f]{64}\Z')
                    self.assertIn('no catalogue refresh, model invocation, account check or runtime dependency',
                                  row['observation_scope'])
                    continue
                self.assertEqual(row['kind'], 'documentation')
                for key in ('requested_url', 'resolved_url'):
                    parsed = urlsplit(row[key])
                    self.assertEqual(parsed.scheme, 'https')
                    self.assertIn(parsed.netloc, ('developers.openai.com', 'learn.chatgpt.com'))
                self.assertIsNone(row['source_revision'])
                self.assertIn('No immutable source revision', row['revision_status'])
                self.assertIn('no service', row['observation_scope'])
        self.assertEqual([row['id'] for row in SOURCES.values() if row['kind'] != 'documentation'],
                         ['codex-cli-0.163.0-catalog'])
        self.assertEqual(SOURCES['codex-advanced']['resolved_url'],
                         'https://learn.chatgpt.com/docs/config-file/config-advanced')
        self.assertIn('upstream', ' '.join(SOURCE_RECORD['limitations']))

    def test_every_capability_claim_and_known_combination_fixture_has_a_source(self):
        for name, row in KNOWLEDGE['models'].items():
            self.assertTrue(row['source_ids'], name)
            self.assertLessEqual(set(row['source_ids']), SOURCES.keys())
            if row['api_effort_values'] is not None:
                self.assertIn(row['api_effort_source'], row['source_ids'])
            else:
                self.assertIsNone(row['api_effort_source'])
            self.assertEqual(bool(row['codex_effort_values']), bool(row['codex_effort_sources']), name)
            self.assertEqual(bool(row['codex_unsupported_effort_values']),
                             bool(row['codex_unsupported_effort_sources']), name)
            self.assertLessEqual(set(row['codex_effort_sources'] + row['codex_unsupported_effort_sources']),
                                 set(row['source_ids']))
            for record in row['documented_defaults'].values():
                self.assertIn(record['source'], SOURCES)
                self.assertEqual(record['scope'], 'api-model')
        for case in CASES:
            self.assertLessEqual(set(case['source_ids']), SOURCES.keys(), case['id'])
            if case['category'] in {'documented_capability', 'known_unsupported_combination'}:
                self.assertTrue(case['source_ids'], case['id'])

    def test_bounded_table_is_not_a_universal_capability_scale(self):
        self.assertEqual(KNOWLEDGE['fixture_schema'], 2)
        self.assertEqual(KNOWLEDGE['match_policy'], 'exact-case-sensitive-identifier-only')
        self.assertEqual(KNOWLEDGE['alias_resolution'], 'none')
        self.assertEqual(len(KNOWLEDGE['models']), 8)
        models = KNOWLEDGE['models']
        api = {name: row['api_effort_values'] for name, row in models.items()}
        self.assertEqual(api['gpt-5.2-codex'], ['low','medium','high','xhigh'])
        for name in ('gpt-6-astra', 'gpt-6.1-sol'):
            self.assertEqual(api[name], ['low','medium','high','xhigh','max'])
            self.assertEqual(models[name]['codex_effort_values'], ['low','medium','high','xhigh','max','ultra'])
        for name in ('gpt-6-sol', 'gpt-6-luna'):
            self.assertEqual(api[name], ['none','low','medium','high','xhigh','max'])
        self.assertEqual(api['gpt-5.2'], ['none','low','medium','high','xhigh'])
        self.assertEqual(models['gpt-6-luna']['codex_unsupported_effort_values'], ['ultra'])
        self.assertEqual(models['gpt-6.1-sol']['documented_defaults']['model_reasoning_effort'],
                         {'value':'medium','scope':'api-model','source':'api-gpt-6.1-sol'})
        for row in models.values():
            self.assertIsNone(row['summary_values'])
            self.assertIsNone(row['verbosity_values'])
            for key in ('api_effort_values', 'codex_effort_values', 'codex_unsupported_effort_values',
                        'supported_effort_values', 'unsupported_effort_values'):
                values = row[key] or []
                self.assertEqual(len(values), len(set(values)))
                for item in values:
                    self.assertIsNotNone(re.fullmatch(PROFILE['effort_pattern'], item))
        for name in ('gpt-5-codex', 'gpt-5.2-2025-12-11'):
            self.assertIsNone(api[name]); self.assertIsNone(models[name]['codex_effort_values'])
            self.assertEqual((models[name]['supported_effort_values'], models[name]['unsupported_effort_values']), ([], []))

    def test_packaged_effort_lists_match_an_independent_evidence_derivation(self):
        layers = KNOWLEDGE['effort_layers']
        self.assertEqual(layers['api_reasoning_effort']['values'], ['none','minimal','low','medium','high','xhigh','max'])
        self.assertEqual(layers['codex_client_effort']['values'], ['ultra'])
        self.assertFalse(set(layers['codex_client_effort']['values']) & API_LEVEL_EFFORTS)
        vocabulary = [*layers['api_reasoning_effort']['values'], *layers['codex_client_effort']['values'], 'future_effort']
        for name, row in KNOWLEDGE['models'].items():
            with self.subTest(model=name):
                derived = {value: effort_evidence(row, value) for value in vocabulary}
                self.assertEqual(row['supported_effort_values'], [v for v in vocabulary if derived[v] == 'documented'])
                self.assertEqual(row['unsupported_effort_values'], [v for v in vocabulary if derived[v] == 'unsupported'])
                self.assertEqual(derived['future_effort'], 'unverified')

    def test_api_only_effort_lists_never_exclude_codex_client_settings(self):
        # Reproduced 2026-10-17 false rejection: Codex advertises ultra for Astra.
        raw = '{"model":"gpt-6-astra","model_reasoning_effort":"ultra"}'
        for config in ({}, {'unknown_model_policy':'reject'}):
            result = interpret_spec(raw, config=config)
            self.assertEqual(result.diagnostic_codes, ())
            self.assertEqual(result.description['raw_spec'], raw)
            self.assertEqual(result.description['requested'], {'model':'gpt-6-astra','model_reasoning_effort':'ultra'})
            self.assertEqual(result.description['capability_check']['documented_options'], ['model_reasoning_effort'])
            self.assertFalse(result.description['capability_check']['service_verified'])
        self.assertNotIn('ultra', KNOWLEDGE['models']['gpt-6-astra']['api_effort_values'])
        for name in ('gpt-6.1-sol', 'gpt-6-sol'):
            self.assertEqual(description(spec(name, model_reasoning_effort='ultra'))['capability_check']['documented_options'],
                             ['model_reasoning_effort'])
        # API-only evidence: ultra is neither established nor excluded for these rows.
        for name in ('gpt-5.2', 'gpt-5.2-codex'):
            result = interpret_spec(spec(name, model_reasoning_effort='ultra'), config={'unknown_model_policy':'reject'})
            self.assertEqual(result.diagnostic_codes, ('codex.unverified_capabilities',))
            self.assertEqual(result.description['requested']['model_reasoning_effort'], 'ultra')
        # The API list still excludes API-level values; Codex documents Luna without ultra.
        for name, value in (('gpt-6-astra','none'), ('gpt-6.1-sol','none'), ('gpt-6.1-sol','minimal'),
                            ('gpt-6-astra','minimal'), ('gpt-6-luna','ultra')):
            self.assert_code(spec(name, model_reasoning_effort=value), 'unsupported_effort')

    def test_sol_6_1_has_an_exact_reviewed_row_and_api_scoped_default(self):
        bare = description('gpt-6.1-sol')
        self.assertEqual(bare['capability_check']['model_status'], 'known')
        self.assertEqual(bare['capability_check']['identity_kind'], 'named-model')
        self.assertEqual(bare['requested'], {'model':'gpt-6.1-sol'})
        self.assertEqual(bare['documented_defaults']['model_reasoning_effort']['scope'], 'api-model')
        self.assertFalse(bare['capability_check']['effective_defaults_resolved'])
        for effort in ('low', 'medium', 'high', 'xhigh', 'max', 'ultra'):
            self.assertEqual(description(spec('gpt-6.1-sol', model_reasoning_effort=effort))['requested']['model_reasoning_effort'], effort)
        for lookalike in ('gpt-6.1-sol-2026', 'GPT-6.1-Sol', 'gpt-6.1'):
            self.assertEqual(description(lookalike)['capability_check']['model_status'], 'unknown')

    def test_bare_and_structured_requests_have_equal_values_but_keep_raw_form(self):
        bare = description(' \r\ngpt-5.2-codex\t')
        structured = description('{"model":"gpt-5.2-\\u0063odex"}')
        self.assertEqual(bare['requested'], structured['requested'])
        self.assertNotEqual(bare['raw_spec'], structured['raw_spec'])
        self.assertEqual(bare['form'], 'bare')
        self.assertEqual(structured['form'], 'object')

    def test_model_identifier_length_boundary_is_ascii_and_exact(self):
        self.assertEqual(description('a' * 256)['requested']['model'], 'a' * 256)
        for raw in ('a' * 257, spec('a' * 257), 'a' * 255 + '\u00e9'):
            self.assert_code(raw, 'model_identifier')
        for model in ('a', 'A_b.1-2/c:3', '123-model', 'vendor/model:revision'):
            self.assertEqual(description(model)['requested']['model'], model)

    def test_raw_utf8_budget_includes_outer_whitespace_and_json_encoding(self):
        prefix = '{"model":"gpt-5.2-codex"}'
        self.assertEqual(description(prefix + ' ' * (16384 - len(prefix)))['raw_spec'],
                         prefix + ' ' * (16384 - len(prefix)))
        self.assert_code(prefix + ' ' * (16385 - len(prefix)), 'spec_size')
        # Code-point count below the byte bound is not permission for excess bytes.
        self.assert_code('m' + '\u00e9' * 8192, 'spec_size')
        self.assert_code('m' + '\u00e9' * 8191, 'model_identifier')

    def test_raw_host_invalid_text_is_not_coerced(self):
        for raw in (None, True, 2, 0.5, [], {}, b'm'):
            self.assert_code(raw, 'spec_type')
        for raw in ('x\x00y', 'x\ud800', 'x\udfff'):
            self.assert_code(raw, 'spec_unicode')

    def test_only_ascii_json_whitespace_is_ignored_outside_syntax(self):
        for char in (' ', '\t', '\r', '\n'):
            self.assertEqual(description(char + 'gpt-5.2-codex' + char)['requested']['model'], 'gpt-5.2-codex')
        for char in ('\u00a0', '\ufeff', '\u200b', '\u2028', '\v', '\f'):
            self.assert_code(char + 'gpt-5.2-codex' + char, 'model_identifier')
        self.assert_code(spec(' gpt-5.2-codex '), 'model_identifier')

    def test_identifier_case_unicode_and_separators_never_normalize(self):
        self.assertEqual(description('GPT-5.2-Codex')['capability_check']['model_status'], 'unknown')
        for name in ('cod\u00e9x', 'code\u0301x', 'cod\u0435x', '\uff43odex', 'm\u202e', 'm//n', '/m', 'm:', '-m'):
            self.assert_code(spec(name), 'model_identifier')
        self.assertEqual(description('codex:m')['requested']['model'], 'codex:m')
        self.assertEqual(description('codex:m')['capability_check']['model_status'], 'unknown')

    def test_json_scalars_are_reserved_and_numeric_ids_can_use_an_object(self):
        for raw in ('null', 'true', 'false', '12', '-12', '0.3', '1e2', '[]', '"m"'):
            self.assert_code(raw, 'object_required')
        for model in ('null', 'true', 'false', '12', '0.3'):
            self.assertEqual(description(spec(model))['requested']['model'], model)
        self.assertEqual(description('123-model')['form'], 'bare')

    def test_duplicate_decoded_keys_reject_instead_of_first_or_last_wins(self):
        for raw in ('{"model":"m","model":"m"}', '{"model":"m","m\\u006fdel":"n"}',
                    '{"model":"m","model_reasoning_summary":"auto","model_reasoning_summary":"none"}',
                    '{"model":"m","x":1,"x":2}', '{"model":{"x":1,"x":2}}'):
            self.assert_code(raw, 'duplicate_option')

    def test_json_comments_trailing_text_and_nonfinite_values_reject(self):
        for raw in ('{"model":"m",}', '{"model":"m"}//x', '{"model":"m"}{}',
                    '{"model":NaN}', '{"model":Infinity}', '{"model":-Infinity}', '{"model":1e9999}',
                    'NaN', 'Infinity', '-Infinity', '{"model":"m\n"}'):
            self.assert_code(raw, 'invalid_json')

    def test_deep_json_and_large_integers_have_bounded_stable_rejections(self):
        self.assertEqual(PROFILE['json_max_depth'], 16)
        self.assert_code('[' * 16 + '0' + ']' * 16, 'object_required')
        self.assert_code('[' * 17 + '0' + ']' * 17, 'invalid_json')
        self.assert_code('[' * 2000 + '0' + ']' * 2000, 'invalid_json')
        self.assert_code(spec('m' + '[' * 40), 'model_identifier')
        self.assert_code('{"model":' + '1' * 8000 + '}', 'option_type')
        self.assert_code('1' * 8000, 'object_required')

    def test_unknown_config_and_codex_execution_settings_are_not_accepted(self):
        for key in ('model_provider', 'model_providers', 'profile', 'auth', 'api_key', 'sandbox', 'approval_policy', 'model'):
            self.assert_code('gpt-5.2-codex', 'unknown_config', {key: 'untrusted'}, 'provider_config')
        self.assertEqual(description('gpt-5.2-codex', MappingProxyType({}))['requested']['model'], 'gpt-5.2-codex')

    def test_default_policy_and_explicit_warn_are_identical(self):
        self.assertEqual(interpret_spec('future-2099', config={}),
                         interpret_spec('future-2099', config={'unknown_model_policy':'warn'}))
        self.assertEqual(PROFILE['config']['unknown_model_policy']['default'], 'warn')

    def test_strict_unknown_policy_does_not_turn_partial_knowledge_into_support(self):
        self.assert_code('future-2099', 'unknown_model', {'unknown_model_policy':'reject'})
        result = interpret_spec(spec('gpt-5-codex', model_reasoning_effort='ultra'),
                                config={'unknown_model_policy':'reject'})
        self.assertEqual(result.diagnostic_codes, ('codex.unverified_capabilities',))
        self.assertEqual(result.description['capability_check']['documented_options'], [])

    def test_known_unsupported_effort_is_rejected_not_clamped_or_dropped(self):
        for name, value in (('gpt-5.2-codex','none'), ('gpt-5.2-codex','max'), ('gpt-6-astra','none'),
                            ('gpt-6-luna','ultra'), ('gpt-5.2','max'), ('gpt-6-sol','minimal')):
            self.assert_code(spec(name, model_reasoning_effort=value), 'unsupported_effort')
        self.assertEqual(description(spec('gpt-6-sol', model_reasoning_effort='none'))['requested']['model_reasoning_effort'], 'none')

    def test_future_effort_token_requires_unverified_capability_warning(self):
        result = interpret_spec(spec('future-2099', model_reasoning_effort='new_mode-2'), config={})
        self.assertEqual(result.description['requested']['model_reasoning_effort'], 'new_mode-2')
        self.assertEqual(result.diagnostic_codes, ('codex.unknown_model','codex.unverified_capabilities'))
        self.assertEqual(result.description['capability_check']['unverified_options'], ['model_reasoning_effort'])

    def test_partial_knowledge_and_snapshot_do_not_inherit_sibling_efforts(self):
        for name in ('gpt-5-codex', 'gpt-5.2-2025-12-11'):
            result = interpret_spec(spec(name, model_reasoning_effort='ultra'), config={})
            self.assertEqual(result.diagnostic_codes, ('codex.unverified_capabilities',))
        # Astra/Sol ultra evidence is exact-identity evidence, not family evidence.
        for name in ('gpt-6-astra-2026-10-01', 'gpt-6.1-sol-mini'):
            result = interpret_spec(spec(name, model_reasoning_effort='ultra'), config={})
            self.assertEqual(result.diagnostic_codes, ('codex.unknown_model', 'codex.unverified_capabilities'))

    def test_prefix_substring_date_suffix_and_aliases_are_not_resolved(self):
        for name in ('gpt-5.2-codex-extra', 'gpt-5.2-codex-2099-01-01', 'vendor/gpt-5.2-codex', 'gpt-5.2-CODEX'):
            result = description(spec(name, model_reasoning_effort='none'))
            self.assertEqual(result['capability_check']['model_status'], 'unknown')
            self.assertEqual(result['requested']['model'], name)
        self.assertEqual(description('gpt-5.2')['requested']['model'], 'gpt-5.2')
        self.assertEqual(description('gpt-5.2-2025-12-11')['requested']['model'], 'gpt-5.2-2025-12-11')

    def test_omission_is_separate_from_explicit_auto_and_medium(self):
        omitted = description('gpt-6-sol')
        explicit = description(spec('gpt-6-sol', model_reasoning_effort='medium',
                                    model_reasoning_summary='auto', model_verbosity='medium'))
        self.assertEqual(omitted['requested'], {'model':'gpt-6-sol'})
        self.assertEqual(omitted['omitted'], list(OPTION_ORDER))
        self.assertEqual(explicit['omitted'], [])
        self.assertEqual(explicit['requested']['model_reasoning_summary'], 'auto')
        self.assertEqual(explicit['requested']['model_verbosity'], 'medium')
        self.assertEqual(omitted['documented_defaults'], explicit['documented_defaults'])
        self.assertFalse(explicit['capability_check']['effective_defaults_resolved'])

    def test_explicit_none_is_a_value_not_missing_or_null(self):
        empty = description('gpt-5.2')
        explicit = description(spec('gpt-5.2', model_reasoning_effort='none', model_reasoning_summary='none'))
        self.assertNotIn('model_reasoning_effort', empty['requested'])
        self.assertEqual(explicit['requested']['model_reasoning_effort'], 'none')
        self.assertEqual(explicit['requested']['model_reasoning_summary'], 'none')
        self.assert_code(spec('gpt-5.2', model_reasoning_effort=None), 'option_type')

    def test_documented_api_default_is_never_an_effective_codex_default(self):
        result = description(spec('gpt-5.2', model_reasoning_effort='high'))
        self.assertEqual(result['requested']['model_reasoning_effort'], 'high')
        self.assertEqual(result['documented_defaults']['model_reasoning_effort'],
                         {'value':'none','scope':'api-model','source':'api-gpt-5.2'})
        self.assertFalse(result['capability_check']['effective_defaults_resolved'])
        self.assertEqual(description('gpt-5.2-codex')['documented_defaults'], {})
        self.assertEqual(description('future-2099')['documented_defaults'], {})

    def test_summary_and_verbosity_are_syntax_checked_without_capability_inference(self):
        result = interpret_spec(spec(model_reasoning_effort='high', model_reasoning_summary='detailed', model_verbosity='low'), config={})
        self.assertEqual(result.description['capability_check']['documented_options'], ['model_reasoning_effort'])
        self.assertEqual(result.description['capability_check']['unverified_options'], ['model_reasoning_summary','model_verbosity'])
        self.assertEqual(result.diagnostic_codes, ('codex.unverified_capabilities',))
        self.assert_code(spec(model_reasoning_summary='automatic'), 'summary_value')
        self.assert_code(spec(model_verbosity='auto'), 'verbosity_value')

    def test_rejection_precedence_is_explicit_and_no_partial_success_escapes(self):
        self.assert_code('{', 'unknown_config', {'model':'m'}, 'provider_config')
        self.assert_code('{"other":1}', 'missing_model')
        self.assert_code('{"model":2,"other":1}', 'unknown_option')
        self.assert_code(spec('future-2099', model_verbosity='auto'), 'verbosity_value', {'unknown_model_policy':'reject'})
        self.assert_code(spec(model_reasoning_effort='none', model_reasoning_summary='auto'), 'unsupported_effort')

    def test_reference_determinism_fresh_results_and_no_input_mutation(self):
        before_cases, before_table = deepcopy(CASES), deepcopy(KNOWLEDGE)
        for case in CASES:
            if not case['accepted']:
                continue
            one = interpret_spec(case['raw_spec'], config=case['config'])
            two = interpret_spec(case['raw_spec'], config=case['config'])
            self.assertEqual(one, two)
            one.description['requested']['model'] = 'mutated'
            one.description['documented_defaults'].clear()
            one.description['capability_check']['documented_options'].clear()
            self.assertEqual(two.description, case['expected']['description'])
        self.assertEqual(CASES, before_cases)
        self.assertEqual(KNOWLEDGE, before_table)

    def test_interpretation_does_not_read_environment_client_files_or_call_network(self):
        def denied(*args, **kwargs):
            raise AssertionError('unexpected I/O or environment default lookup')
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
                if case['accepted']:
                    self.assertEqual(interpret_spec(case['raw_spec'], config=case['config']).description,
                                     case['expected']['description'])

    def test_success_fixtures_round_trip_through_real_host_result_boundary(self):
        for case in CASES:
            if not case['accepted']:
                continue
            result = interpret_spec(case['raw_spec'], config=case['config'])
            diagnostics = tuple(Diagnostic(code, 'Offline contract warning.', 'warning') for code in result.diagnostic_codes)
            resolution = result_from_plugin({'provider':'codex','spec':case['raw_spec']}, IDENTITY,
                                           ModelSpecResult(result.description, diagnostics))
            self.assertEqual(resolution.status, 'valid', case['id'])
            envelope = resolution.to_dict()
            self.assertEqual(envelope['model_override'], {'provider':'codex','spec':case['raw_spec']})
            data = envelope['model_resolution']
            self.assertEqual(data['description'], case['expected']['description'])
            self.assertEqual([d['code'] for d in data['diagnostics']], case['expected']['diagnostic_codes'])
            self.assertEqual(json.loads(json.dumps(data, allow_nan=False, ensure_ascii=True)), data)

    def test_spec_and_config_errors_have_distinct_existing_host_outcomes(self):
        request = {'provider':'codex','spec':'gpt-5.2-codex'}
        for error_type, status, reason in ((InvalidModelSpecError,'invalid','invalid_model_spec'),
                                          (InvalidProviderConfigError,'plugin_error','invalid_provider_config')):
            result = result_from_exception(request, IDENTITY, error_type('Rejected by contract.',
                diagnostics=(Diagnostic('codex.unknown_model', 'Not established.', 'error'),)))
            self.assertEqual((result.status, result.reason), (status, reason))

    def test_description_schema_is_closed_at_every_object_level(self):
        paths = [(), ('requested',), ('documented_defaults',), ('capability_check',),
                 ('documented_defaults','model_reasoning_effort')]
        for path in paths:
            value = description('gpt-5.2')
            target = value
            for part in path:
                target = target[part]
            target['command'] = 'never execute'
            with self.subTest(path=path), self.assertRaises(DescriptionViolation):
                validate_description(value)

    def test_schema_and_relational_checks_reject_missing_required_fields(self):
        base = description('gpt-5.2')
        for key in base:
            value = deepcopy(base); del value[key]
            with self.subTest(key=key), self.assertRaises(DescriptionViolation):
                validate_description(value)
        for key in base['capability_check']:
            value = deepcopy(base); del value['capability_check'][key]
            with self.subTest(key=key), self.assertRaises(DescriptionViolation):
                validate_description(value)

    def test_false_execution_claims_are_not_interchangeable_with_zero(self):
        for key in ('service_verified', 'effective_defaults_resolved'):
            for invalid in (True, 0, 1, 'false', None):
                value = description(); value['capability_check'][key] = invalid
                with self.subTest(key=key, value=invalid), self.assertRaises(DescriptionViolation):
                    validate_description(value)

    def test_description_raw_byte_limit_is_separate_from_json_schema_char_limit(self):
        value = description(); value['raw_spec'] = 'm' + '\u00e9' * 8192
        _schema_check(value, DESCRIPTION_SCHEMA)
        with self.assertRaises(DescriptionViolation):
            validate_description(value)
        for text in ('\ud800', '\x00'):
            value['raw_spec'] = text
            with self.assertRaises(DescriptionViolation):
                validate_description(value)

    def test_description_patterns_do_not_accept_a_trailing_newline(self):
        for key in ('model', 'model_reasoning_effort'):
            value = description(spec(model_reasoning_effort='high'))
            value['requested'][key] += '\n'
            with self.assertRaises(DescriptionViolation):
                _schema_check(value, DESCRIPTION_SCHEMA)

    def test_description_partition_rejects_duplicates_omissions_and_overlap(self):
        raw = spec(model_reasoning_effort='high', model_verbosity='low')
        mutations = [lambda v: v['omitted'].clear(),
            lambda v: v['omitted'].append('model_reasoning_summary'),
            lambda v: v['capability_check']['documented_options'].append('model_verbosity'),
            lambda v: v['capability_check']['unverified_options'].clear(),
            lambda v: v['capability_check']['documented_options'].append('model_reasoning_effort')]
        for mutate in mutations:
            value = description(raw); mutate(value)
            with self.assertRaises(DescriptionViolation):
                validate_description(value)

    def test_unknown_description_cannot_claim_capabilities_or_defaults(self):
        mutations = [lambda v: v['capability_check'].update(identity_kind='alias'),
            lambda v: v['documented_defaults'].update(description('gpt-5.2')['documented_defaults']),
            lambda v: v['capability_check'].update(documented_options=['model_reasoning_effort'],unverified_options=[])]
        for mutate in mutations:
            value = description(spec('future-2099', model_reasoning_effort='high')); mutate(value)
            with self.assertRaises(DescriptionViolation):
                validate_description(value)

    def test_schema_checker_rejects_unsupported_validation_keywords(self):
        with self.assertRaisesRegex(DescriptionViolation, 'unsupported schema keyword'):
            _schema_check({}, {'type':'object','newUnsupportedConstraint':True})

    def test_native_boundary_marker_matches_existing_host_validation(self):
        for case in CASES:
            pair = {'provider':'codex', 'spec':case['raw_spec']}
            try:
                validate_model_override(pair)
                valid = True
            except TaskError:
                valid = False
            self.assertEqual(valid, case['native_input_valid'], case['id'])

    def test_bare_description_cannot_introduce_optional_controls(self):
        value = description(spec(model_reasoning_effort='high'))
        value['form'] = 'bare'
        with self.assertRaises(DescriptionViolation):
            validate_description(value)

    def test_safe_description_has_no_command_auth_profile_transport_or_scheduling_fields(self):
        for case in CASES:
            if not case['accepted']:
                continue
            value = case['expected']['description']
            self.assertEqual(set(value), {'schema','provider','raw_spec','form','requested',
                                         'omitted','documented_defaults','capability_check'})
            self.assertEqual(set(value['requested']) - {'model'}, set(OPTION_ORDER) - set(value['omitted']))
        self.assertFalse(PROFILE['implicit_alias_resolution'])
        self.assertFalse(PROFILE['effective_defaults_resolved'])

    def test_fixture_documents_and_source_distribution_patterns_are_present(self):
        self.assertTrue((ROOT/'docs/PROVIDER-CODEX-GRAMMAR.md').is_file())
        self.assertTrue((FIXTURES/'README.md').is_file())
        manifest = (ROOT/'MANIFEST.in').read_text(encoding='utf-8')
        self.assertRegex(manifest, r'recursive-include tests .*\*\.json')
        self.assertRegex(manifest, r'recursive-include docs .*\*\.md')
        documentation = (ROOT/'docs/PROVIDER-CODEX-GRAMMAR.md').read_text(encoding='utf-8')
        self.assertIn('17.02', documentation)
        self.assertIn('2026-10-17', documentation)
        self.assertIn('client-level', documentation)
        self.assertIn('service_verified', documentation)
        self.assertIn('unknown_model_policy', documentation)


if __name__ == '__main__':
    unittest.main()
