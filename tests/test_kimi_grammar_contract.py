"""Task 20.01: offline specification, literal fixtures and public-result shape.

This is not discovery/worker/installed-provider qualification (20.02/20.03).
Corpus cases are subtests, not additional unittest methods or service requests.
"""
from collections.abc import Mapping
from contextlib import ExitStack
from copy import deepcopy
from datetime import date
import json
from pathlib import Path
import re
import shlex
from types import MappingProxyType
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit

import kimi_grammar_contract as reference
from kimi_grammar_contract import (
    ContractViolation, CONTROL_ORDER, DESCRIPTION_SCHEMA, DescriptionViolation,
    FIXTURES, KNOWLEDGE, OPTION_ORDER, PROFILE, _schema_check, interpret_spec,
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
IDENTITY = PluginIdentity(1, 'kimi', 'contract-fixture-1', PROFILE['description_schema'])


def spec(model='kimi-k3', **options):
    return json.dumps({'model': model, **options}, ensure_ascii=True, separators=(',', ':'))


def result(model='kimi-k3', **options):
    return interpret_spec(spec(model, **options), config={})


class KimiGrammarContractTests(unittest.TestCase):
    def assert_code(self, raw, code, config=None, kind='model_spec'):
        with self.assertRaises(ContractViolation) as caught:
            interpret_spec(raw, config={} if config is None else config)
        self.assertEqual(caught.exception.code, 'kimi.' + code)
        self.assertEqual(caught.exception.kind, kind)
        self.assertFalse(hasattr(caught.exception, 'description'))

    def test_versions_scope_and_literal_corpus_coverage(self):
        self.assertEqual(PROFILE['owner_task'], '20.01')
        self.assertEqual(PROFILE['provider_id'], 'kimi')
        self.assertEqual(PROFILE['provider_api_version'], 1)
        self.assertEqual(PROFILE['grammar_version'], 1)
        self.assertEqual(PROFILE['runtime_provider_implemented_by'], '20.02')
        self.assertEqual(PROFILE['installed_workflows_owned_by'], '20.03')
        self.assertFalse(hasattr(reference, 'PLUGIN'))
        self.assertFalse(hasattr(reference, 'plugin'))
        for key in ('fixture_schema', 'grammar_version', 'description_schema', 'capability_revision'):
            self.assertEqual(PROFILE[key], CORPUS[key])
        self.assertEqual(PROFILE['capability_revision'], 'kimi-capabilities-2026-10-05.1')
        self.assertEqual(KNOWLEDGE['revision'], PROFILE['capability_revision'])
        self.assertEqual(SOURCE_RECORD['review_revision'], KNOWLEDGE['revision'])
        self.assertEqual(DESCRIPTION_SCHEMA['$id'], 'urn:queuetie:kimi:model:v1')
        self.assertEqual(len(CASES), 378)
        self.assertEqual(sum(c['accepted'] for c in CASES), 115)
        self.assertEqual(len({c['id'] for c in CASES}), len(CASES))
        required = {'known_identity', 'documented_capability', 'omitted', 'explicit_default',
                    'alias', 'forward_compatible', 'strict_unknown', 'malformed', 'wrong_type',
                    'duplicate', 'whitespace_unicode', 'boundary', 'known_unsupported_combination',
                    'surface', 'config', 'excluded_option', 'partial_knowledge', 'precedence'}
        self.assertLessEqual(required, {c['category'] for c in CASES})
        for case in CASES:
            self.assertEqual(set(case), {'id', 'category', 'raw_spec', 'config', 'native_input_valid',
                                        'accepted', 'source_ids', 'rationale', 'expected'})
            self.assertTrue(case['rationale'], case['id'])

    def test_replay_all_literal_cases_with_full_descriptions_and_errors(self):
        for case in CASES:
            with self.subTest(case=case['id']):
                if case['accepted']:
                    actual = interpret_spec(case['raw_spec'], config=case['config'])
                    self.assertEqual(actual.description, case['expected']['description'])
                    self.assertEqual(list(actual.diagnostic_codes), case['expected']['diagnostic_codes'])
                    validate_description(actual.description)
                    self.assertEqual(json.loads(json.dumps(actual.description, allow_nan=False)),
                                     actual.description)
                else:
                    with self.assertRaises(ContractViolation) as caught:
                        interpret_spec(case['raw_spec'], config=case['config'])
                    self.assertEqual(caught.exception.kind, case['expected']['error_kind'])
                    self.assertEqual(caught.exception.code, case['expected']['code'])

    def test_every_declared_error_warning_and_uncertainty_is_exercised(self):
        for kind, key in (('model_spec', 'model_error_codes'), ('provider_config', 'config_error_codes')):
            exercised = {c['expected']['code'] for c in CASES if not c['accepted']
                         and c['expected']['error_kind'] == kind}
            self.assertEqual(exercised, set(PROFILE[key]))
        self.assertEqual({w for c in CASES if c['accepted'] for w in c['expected']['diagnostic_codes']},
                         set(PROFILE['warning_codes']))
        self.assertEqual({u for c in CASES if c['accepted']
                          for u in c['expected']['description']['capability_check']['uncertainties']},
                         set(PROFILE['uncertainty_ids']))

    def test_primary_sources_are_dated_and_do_not_claim_immutable_vendor_pins(self):
        self.assertEqual(len(SOURCES), 10)
        self.assertEqual(len(SOURCES), len(SOURCE_RECORD['sources']))
        for source in SOURCES.values():
            with self.subTest(source=source['id']):
                self.assertEqual(date.fromisoformat(source['retrieved_on_utc']), date(2026, 10, 5))
                self.assertIsNone(source['source_revision'])
                self.assertIsNone(source['page_last_updated'])
                self.assertIn('No immutable source revision', source['revision_status'])
                self.assertTrue(source['section'])
                self.assertTrue(source['facts'])
                self.assertTrue(source['uncertainties'])
                self.assertIn('no service', source['observation_scope'])
                for key in ('requested_url', 'resolved_url'):
                    parsed = urlsplit(source[key])
                    self.assertEqual(parsed.scheme, 'https')
                    self.assertIn(parsed.netloc, ('platform.kimi.ai', 'www.kimi.com'))
        self.assertTrue(SOURCE_RECORD['limitations'])
        for source in ('kimi-thinking', 'kimi-parameters'):
            self.assertTrue(any('conflict' in s for s in SOURCES[source]['uncertainties']))

    def test_capability_and_fixture_claims_are_attributed_to_reviewed_sources(self):
        self.assertEqual(set(KNOWLEDGE['surface_sources']), set(PROFILE['surfaces']))
        for ids in KNOWLEDGE['surface_sources'].values():
            self.assertTrue(ids)
            self.assertLessEqual(set(ids), SOURCES.keys())
        for name, row in KNOWLEDGE['models'].items():
            with self.subTest(model=name):
                self.assertTrue(row['source_ids'])
                self.assertLessEqual(set(row['source_ids']), SOURCES.keys())
                self.assertEqual(set(row['surface_profiles']), set(PROFILE['surfaces']))
                self.assertLessEqual(set(row['surface_conflicts']), set(PROFILE['surfaces']))
                for value in row['surface_profiles'].values():
                    self.assertTrue(value is None or value is False or value in KNOWLEDGE['profiles'])
        for name, row in KNOWLEDGE['profiles'].items():
            self.assertLessEqual(set(row['source_ids']), SOURCES.keys())
            if name != 'unverified':
                self.assertTrue(row['source_ids'])
            for entry in row['documented_defaults'].values():
                self.assertIn(entry['source'], row['source_ids'])
                self.assertEqual(entry['scope'], 'chat-completions')
        for exclusion in KNOWLEDGE['excluded_controls']:
            self.assertTrue(exclusion['rule'])
            self.assertLessEqual(set(exclusion['source_ids']), SOURCES.keys())
        for case in CASES:
            self.assertLessEqual(set(case['source_ids']), SOURCES.keys(), case['id'])
            if case['category'] in ('known_identity', 'documented_capability', 'known_unsupported_combination', 'alias'):
                self.assertTrue(case['source_ids'], case['id'])

    def test_exact_model_and_surface_profile_table_has_no_family_heuristic(self):
        self.assertEqual(KNOWLEDGE['match_policy'], 'exact-case-sensitive-identifier-only')
        self.assertEqual(KNOWLEDGE['alias_resolution'], 'none')
        self.assertEqual(KNOWLEDGE['model_pin_scope'], 'reviewed-name-not-immutable-service-target')
        self.assertEqual(set(KNOWLEDGE['models']), {'kimi-k3', 'kimi-k2.6', 'kimi-k2.7-code',
                         'kimi-k2.7-code-highspeed', 'k3', 'k3-256k', 'kimi-for-coding', 'kimi-for-coding-highspeed'})
        self.assertEqual(KNOWLEDGE['models']['kimi-k3']['surface_profiles']['chat-completions'], 'k3-chat')
        self.assertEqual(KNOWLEDGE['models']['kimi-k2.6']['surface_profiles']['chat-completions'], 'k26-chat')
        for model in ('kimi-k2.7-code', 'kimi-k2.7-code-highspeed'):
            self.assertEqual(KNOWLEDGE['models'][model]['surface_profiles']['chat-completions'], 'k27-chat')
        for name in KNOWLEDGE['models']:
            self.assertIsNotNone(re.fullmatch(PROFILE['model_pattern'], name, re.ASCII))
        self.assertEqual(result('kimi-k3-future', surface='chat-completions', thinking={'type':'disabled'}).
                         diagnostic_codes, ('kimi.unknown_model', 'kimi.unverified_capabilities'))

    def test_no_shared_thinking_switch_or_universal_effort_is_assumed(self):
        for thinking in ({'type':'enabled'}, {'type':'disabled'}, {'keep':None}, {'keep':'all'}):
            self.assert_code(spec(surface='chat-completions', thinking=thinking), 'unsupported_thinking')
            self.assertEqual(result('kimi-k2.6', surface='chat-completions', thinking=thinking).diagnostic_codes, ())
        for model in ('kimi-k2.6', 'kimi-k2.7-code', 'kimi-k2.7-code-highspeed'):
            for effort in ('low', 'high', 'max'):
                self.assert_code(spec(model, surface='chat-completions', reasoning_effort=effort), 'unsupported_effort')
        for effort in ('low', 'high', 'max'):
            self.assertEqual(result(surface='chat-completions', reasoning_effort=effort).diagnostic_codes, ())

    def test_k27_partial_thinking_conflict_is_visible_and_not_repaired(self):
        for model in ('kimi-k2.7-code', 'kimi-k2.7-code-highspeed'):
            for thinking in ({'type':'enabled'}, {'keep':'all'}):
                checked = result(model, surface='chat-completions', thinking=thinking)
                self.assertEqual(checked.description['requested']['thinking'], thinking)
                cap = checked.description['capability_check']
                self.assertEqual(cap['documented_options'], ['surface'])
                self.assertEqual(cap['unverified_options'], ['thinking.'+key for key in thinking])
                self.assertEqual(cap['uncertainties'], ['partial-k27-thinking-documentation-conflict'])
                self.assertEqual(checked.diagnostic_codes,
                                 ('kimi.conflicting_documentation', 'kimi.unverified_capabilities'))
            full = result(model, surface='chat-completions', thinking={'type':'enabled', 'keep':'all'})
            self.assertEqual(full.diagnostic_codes, ())
            for thinking, code in (({'type':'disabled'}, 'unsupported_thinking'),
                                   ({'keep':None}, 'unsupported_keep')):
                self.assert_code(spec(model, surface='chat-completions', thinking=thinking), code)

    def test_k26_disabled_history_combination_is_unverified_not_vendor_rejected(self):
        checked = result('kimi-k2.6', surface='chat-completions', thinking={'type':'disabled', 'keep':'all'})
        self.assertEqual(checked.description['requested']['thinking'], {'type':'disabled', 'keep':'all'})
        self.assertEqual(checked.diagnostic_codes, ('kimi.unverified_combination', 'kimi.unverified_capabilities'))
        self.assertEqual(checked.description['capability_check']['unverified_options'], ['thinking.type', 'thinking.keep'])

    def test_surface_specific_restrictions_do_not_leak_to_other_protocols(self):
        for surface in ('responses', 'messages'):
            checked = result(surface=surface, reasoning_effort='max')
            self.assertEqual(checked.description['capability_check']['documented_options'], ['surface'])
            self.assertEqual(checked.description['capability_check']['unverified_options'], ['reasoning_effort'])
            self.assertEqual(checked.description['documented_defaults'], {})
            self.assertEqual(checked.diagnostic_codes, ('kimi.unverified_capabilities',))
        for model in ('kimi-k2.6', 'kimi-k2.7-code', 'kimi-k2.7-code-highspeed'):
            self.assert_code(spec(model, surface='responses'), 'unsupported_surface')
            checked = result(model, surface='messages', reasoning_effort='max')
            self.assertEqual(checked.diagnostic_codes, ('kimi.conflicting_documentation', 'kimi.unverified_capabilities'))
            self.assertEqual(checked.description['capability_check']['surface_status'], 'unverified')
        self.assertEqual(result(surface='messages', thinking={'type':'disabled'}).diagnostic_codes,
                         ('kimi.unverified_capabilities',))

    def test_symbolic_code_identifiers_never_expand_or_inherit_platform_defaults(self):
        for model in ('k3', 'k3-256k', 'kimi-for-coding', 'kimi-for-coding-highspeed'):
            for surface in ('code-chat-completions', 'code-messages'):
                raw = spec(model, surface=surface, reasoning_effort='max', thinking={'type':'disabled'})
                checked = interpret_spec(raw, config={'unknown_model_policy':'reject'})
                self.assertEqual(checked.description['requested']['model'], model)
                self.assertEqual(checked.description['raw_spec'], raw)
                self.assertEqual(checked.description['documented_defaults'], {})
                self.assertEqual(checked.diagnostic_codes, ('kimi.symbolic_model', 'kimi.unverified_capabilities'))
                cap = checked.description['capability_check']
                self.assertFalse(cap['alias_resolved'])
                self.assertEqual(cap['documented_options'], ['surface'])
                self.assertNotIn('resolved_model', checked.description)
        self.assert_code(spec('k3', surface='code-messages', reasoning_effort='medium'), 'effort_value')

    def test_unknown_policy_is_explicit_local_and_not_a_live_catalogue(self):
        for model in ('kimi-future-2099', 'default', 'latest', 'kimi-latest', 'KIMI-K3', 'moonshot-v1-8k'):
            raw = spec(model, surface='chat-completions', reasoning_effort='max', thinking={'type':'disabled', 'keep':None})
            checked = interpret_spec(raw, config={})
            self.assertEqual(checked.diagnostic_codes, ('kimi.unknown_model', 'kimi.unverified_capabilities'))
            self.assertEqual(checked.description['capability_check']['unverified_options'], list(CONTROL_ORDER))
            self.assertEqual(checked.description['documented_defaults'], {})
            self.assert_code(raw, 'unknown_model', config={'unknown_model_policy':'reject'})
        for policy in ('warn', 'reject'):
            self.assert_code(spec(surface='chat-completions', thinking={'type':'enabled'}), 'unsupported_thinking',
                             config={'unknown_model_policy':policy})

    def test_omission_explicit_null_and_explicit_defaults_stay_distinct(self):
        bare = result().description
        omitted = result(surface='chat-completions').description
        explicit = result(surface='chat-completions', reasoning_effort='max').description
        self.assertEqual(bare['documented_defaults'], {})
        self.assertEqual(omitted['documented_defaults'], explicit['documented_defaults'])
        self.assertNotIn('reasoning_effort', omitted['requested'])
        self.assertEqual(explicit['requested']['reasoning_effort'], 'max')
        self.assertIn('reasoning_effort', omitted['omitted_paths'])
        self.assertNotIn('reasoning_effort', explicit['omitted_paths'])
        implicit = result('kimi-k2.6', surface='chat-completions').description
        null = result('kimi-k2.6', surface='chat-completions', thinking={'keep':None}).description
        self.assertEqual(implicit['documented_defaults'], null['documented_defaults'])
        self.assertNotIn('thinking', implicit['requested'])
        self.assertEqual(null['requested']['thinking'], {'keep':None})
        self.assertNotIn('thinking', null['omitted'])
        self.assertIn('thinking.type', null['omitted_paths'])
        self.assertNotIn('thinking.keep', null['omitted_paths'])
        self.assert_code(spec('kimi-k2.6', surface='chat-completions', thinking=None), 'option_type')
        self.assert_code(spec('kimi-k2.6', surface='chat-completions', thinking={}), 'empty_thinking')

    def test_exact_raw_spelling_and_permuted_json_keys_are_preserved(self):
        a = interpret_spec(' \tkimi-k3\n', config={}).description
        b = interpret_spec('{"mo\\u0064el":"kimi-k\\u0033"}', config={}).description
        self.assertEqual(a['requested'], b['requested'])
        self.assertNotEqual(a['raw_spec'], b['raw_spec'])
        self.assertEqual((a['form'], b['form']), ('bare', 'object'))
        raw = '{"thinking":{"keep":null,"type":"enabled"},"model":"kimi-k2.6","surface":"chat-completions"}'
        actual = interpret_spec(raw, config={})
        expected = result('kimi-k2.6', surface='chat-completions', thinking={'type':'enabled', 'keep':None})
        self.assertEqual(actual.description['requested'], expected.description['requested'])
        self.assertEqual(actual.description['raw_spec'], raw)
        self.assertEqual(actual.diagnostic_codes, ())

    def test_resource_and_unicode_bounds_are_exact(self):
        self.assertEqual(PROFILE['raw_max_utf8_bytes'], 16384)
        self.assertEqual(PROFILE['model_max_ascii_bytes'], 256)
        self.assertEqual(PROFILE['json_max_depth'], 16)
        self.assertEqual(PROFILE['outer_whitespace'], ' \t\r\n')
        self.assertEqual(interpret_spec('m'*256, config={}).description['requested']['model'], 'm'*256)
        self.assert_code('m'*257, 'model_identifier')
        self.assertEqual(interpret_spec('kimi-k3'+' '*(16384-7), config={}).description['requested']['model'], 'kimi-k3')
        self.assert_code('kimi-k3'+' '*(16385-7), 'spec_too_large')
        self.assert_code('m'+'é'*8192, 'spec_too_large')
        for forbidden in ('\x00', '\ud800', '\udfff'):
            self.assert_code('kimi-k3'+forbidden, 'spec_unicode')
            self.assert_code(spec('kimi-k3'+forbidden), 'model_identifier')
        for space in ('\u00a0', '\u2003', '\u2028', '\v', '\f', '\ufeff'):
            self.assert_code(space+'kimi-k3', 'model_identifier')

    def test_duplicate_decoded_keys_are_rejected_at_every_depth_before_unknown_options(self):
        for raw in ('{"model":"kimi-k3","mo\\u0064el":"kimi-k3"}',
                    '{"model":"kimi-k2.6","thinking":{"keep":null,"ke\\u0065p":"all"}}',
                    '{"unrecognized":{"a":0,"a":1}}'):
            self.assert_code(raw, 'duplicate_option')
        self.assert_code('{"model":"kimi-k3","unrecognized":[NaN]}', 'invalid_json')
        self.assert_code('['*17 + '0' + ']'*17, 'invalid_json')
        self.assert_code('['*16 + '0' + ']'*16, 'object_required')
        self.assert_code(spec('['*40), 'model_identifier')

    def test_json_number_and_scalar_selection_is_unambiguous(self):
        for text in ('123', 'null', 'false', 'true', '1e0', '-1', '1.25', '"kimi-k3"'):
            self.assert_code(text, 'object_required')
        for text in ('NaN', 'Infinity', '-Infinity'):
            self.assert_code(text, 'invalid_json')
        for model in ('123', 'false', 'NaN', '01'):
            self.assertEqual(result(model).description['requested']['model'], model)
        self.assertEqual(interpret_spec('01', config={}).description['form'], 'bare')
        self.assert_code('{"model":'+'9'*4500+'}', 'option_type')
        self.assert_code('{"model":"kimi-k3","reasoning_effort":1e10000}', 'invalid_json')
        self.assert_code('{"model":"kimi-k3","reasoning_effort":1e308}', 'option_type')

    def test_native_override_validation_is_independent_of_provider_grammar(self):
        for case in CASES:
            request = {'provider':'kimi', 'spec':case['raw_spec']}
            before = deepcopy(request)
            with self.subTest(case=case['id']):
                if case['native_input_valid']:
                    validate_model_override(request)
                else:
                    with self.assertRaises(TaskError):
                        validate_model_override(request)
                self.assertEqual(request, before)
        # Native structural validity must not expand a model alias or parse JSON.
        validate_model_override({'provider':'kimi', 'spec':'not a parsed model {request}'})

    def test_mapping_configuration_is_read_only_and_not_coerced(self):
        config = {'unknown_model_policy':'warn'}
        self.assertEqual(interpret_spec('new-model', config=MappingProxyType(config)).diagnostic_codes,
                         ('kimi.unknown_model',))
        self.assertEqual(config, {'unknown_model_policy':'warn'})
        for config in ({0:'warn'}, {'unknown_model_policy':False}, {'api_key':'fixture-not-a-credential'}):
            snapshot = deepcopy(config)
            with self.assertRaises(ContractViolation) as caught:
                interpret_spec('{', config=config)
            self.assertEqual(caught.exception.kind, 'provider_config')
            self.assertEqual(config, snapshot)
        class Text(str):
            pass
        for raw in (b'kimi-k3', Text('kimi-k3')):
            self.assert_code(raw, 'spec_type')

    def test_syntax_and_config_errors_precede_capability_checks(self):
        self.assert_code('{', 'config_value', config={'unknown_model_policy':False}, kind='provider_config')
        self.assert_code('{"other":true}', 'missing_model')
        self.assert_code(spec(surface='chat-completions', thinking={'type':'disabled'}, other=1), 'unknown_option')
        self.assert_code(spec('new-model', reasoning_effort=False), 'option_type', config={'unknown_model_policy':'reject'})
        self.assert_code(spec('new-model', reasoning_effort='high'), 'surface_required', config={'unknown_model_policy':'reject'})

    def test_results_and_captured_defaults_do_not_share_mutable_objects(self):
        raw = spec('kimi-k2.6', surface='chat-completions', thinking={'keep':None})
        before = deepcopy(KNOWLEDGE)
        first = interpret_spec(raw, config={})
        expected = deepcopy(first.description)
        first.description['documented_defaults']['thinking.keep']['value'] = 'all'
        first.description['requested']['thinking']['keep'] = 'all'
        first.description['capability_check']['documented_options'].clear()
        self.assertEqual(KNOWLEDGE, before)
        self.assertEqual(interpret_spec(raw, config={}).description, expected)

    def test_no_environment_credentials_files_subprocess_or_network_during_interpretation(self):
        def denied(*args, **kwargs):
            raise AssertionError('interpretation attempted ambient I/O')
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
                        actual = interpret_spec(case['raw_spec'], config=case['config'])
                        self.assertEqual(actual.description, case['expected']['description'])
                    else:
                        with self.assertRaises(ContractViolation):
                            interpret_spec(case['raw_spec'], config=case['config'])

    def test_accepted_descriptions_fit_public_sdk_without_a_runtime_plugin(self):
        for case in CASES:
            if not case['accepted']:
                continue
            checked = interpret_spec(case['raw_spec'], config=case['config'])
            diagnostics = tuple(Diagnostic(code, 'Offline request evidence only.', 'warning') for code in checked.diagnostic_codes)
            request = {'provider':'kimi', 'spec':case['raw_spec']}
            resolution = result_from_plugin(request, IDENTITY, ModelSpecResult(checked.description, diagnostics))
            with self.subTest(case=case['id']):
                self.assertEqual(resolution.status, 'valid')
                envelope = resolution.to_dict()
                self.assertEqual(envelope['model_override'], request)
                data = envelope['model_resolution']
                self.assertEqual(data['description'], case['expected']['description'])
                self.assertEqual([d['code'] for d in data['diagnostics']], case['expected']['diagnostic_codes'])
                self.assertEqual(json.loads(json.dumps(data, allow_nan=False)), data)
                self.assertTrue(all(d['severity'] == 'warning' and d['message'] for d in data['diagnostics']))

    def test_typed_model_and_config_errors_map_to_distinct_public_host_outcomes(self):
        for error_type, status, reason in ((InvalidModelSpecError,'invalid','invalid_model_spec'),
                                          (InvalidProviderConfigError,'plugin_error','invalid_provider_config')):
            resolution = result_from_exception({'provider':'kimi', 'spec':'kimi-k3'}, IDENTITY,
                error_type('Rejected by contract.', diagnostics=(Diagnostic('kimi.unknown_model', 'Unverified name.', 'error'),)))
            self.assertEqual((resolution.status, resolution.reason), (status, reason))

    def test_closed_schema_at_every_nested_object_level(self):
        base = result('kimi-k2.6', surface='chat-completions', thinking={'type':'enabled', 'keep':None}).description
        for path in ((), ('requested',), ('requested','thinking'), ('documented_defaults',),
                     ('documented_defaults','thinking.type'), ('documented_defaults','thinking.keep'), ('capability_check',)):
            changed = deepcopy(base)
            target = changed
            for key in path:
                target = target[key]
            target['extra'] = 'never execute'
            with self.subTest(path=path), self.assertRaises(DescriptionViolation):
                validate_description(changed)

    def test_required_envelope_fields_and_no_extra_default_are_enforced(self):
        base = result(surface='chat-completions', reasoning_effort='max').description
        for path in ((), ('capability_check',), ('documented_defaults','reasoning_effort')):
            original = base
            for key in path:
                original = original[key]
            for key in original:
                changed = deepcopy(base)
                target = changed
                for part in path:
                    target = target[part]
                del target[key]
                with self.subTest(path=path, key=key), self.assertRaises(DescriptionViolation):
                    validate_description(changed)
        changed = deepcopy(base)
        del changed['requested']['model']
        with self.assertRaises(DescriptionViolation):
            validate_description(changed)
        changed = deepcopy(base)
        changed['requested']['thinking'] = {}
        with self.assertRaises(DescriptionViolation):
            _schema_check(changed, DESCRIPTION_SCHEMA)

    def test_false_proof_flags_cannot_be_true_or_merely_falsy(self):
        for key in ('service_verified', 'effective_defaults_resolved', 'alias_resolved'):
            for invalid in (True, 0, 1, 'false', None):
                changed = result().description
                changed['capability_check'][key] = invalid
                with self.subTest(key=key, value=invalid), self.assertRaises(DescriptionViolation):
                    validate_description(changed)

    def test_schema_shape_does_not_replace_raw_utf8_or_presence_invariants(self):
        changed = result().description
        changed['raw_spec'] = 'm' + 'é'*8192
        _schema_check(changed, DESCRIPTION_SCHEMA)
        with self.assertRaises(DescriptionViolation):
            validate_description(changed)
        for raw in ('m\x00', 'm\ud800', 'm\udfff'):
            changed['raw_spec'] = raw
            with self.assertRaises(DescriptionViolation):
                validate_description(changed)
        changed = result().description
        changed['requested']['model'] += '\n'
        with self.assertRaises(DescriptionViolation):
            _schema_check(changed, DESCRIPTION_SCHEMA)
        changed = result('kimi-k2.6', surface='chat-completions', thinking={'keep':None}).description
        changed['requested']['thinking']['keep'] = False
        with self.assertRaises(DescriptionViolation):
            _schema_check(changed, DESCRIPTION_SCHEMA)

    def test_schema_rejects_shape_valid_but_false_capability_or_presence_evidence(self):
        base = result(surface='responses', reasoning_effort='max').description
        mutations = [
            lambda d: d['requested'].update(model='kimi-k2.6'),
            lambda d: d['capability_check'].update(revision='made-up-review'),
            lambda d: d['capability_check'].update(model_status='unknown'),
            lambda d: d['capability_check'].update(identity_kind='symbolic-code'),
            lambda d: d['capability_check'].update(surface_status='unverified'),
            lambda d: d['capability_check'].update(documented_options=['surface','reasoning_effort'], unverified_options=[]),
            lambda d: d['capability_check'].update(uncertainties=['partial-k27-thinking-documentation-conflict']),
            lambda d: d.update(omitted=[]),
            lambda d: d.update(omitted_paths=[]),
            lambda d: d.update(form='bare'),
            lambda d: d.update(documented_defaults={'reasoning_effort':{'value':'max','scope':'chat-completions','source':'kimi-effort'}}),
        ]
        for i, mutate in enumerate(mutations):
            changed = deepcopy(base)
            mutate(changed)
            _schema_check(changed, DESCRIPTION_SCHEMA)
            with self.subTest(mutation=i), self.assertRaises(DescriptionViolation):
                validate_description(changed)

    def test_schema_validator_fails_closed_for_unknown_keywords_and_duplicate_arrays(self):
        schema = deepcopy(DESCRIPTION_SCHEMA)
        schema['silently_ignored_keyword'] = True
        with self.assertRaises(DescriptionViolation):
            _schema_check(result().description, schema)
        schema = deepcopy(DESCRIPTION_SCHEMA)
        schema['properties']['requested']['properties']['model']['format'] = 'unimplemented'
        with self.assertRaises(DescriptionViolation):
            _schema_check(result().description, schema)
        changed = result().description
        changed['omitted_paths'].append(changed['omitted_paths'][0])
        with self.assertRaises(DescriptionViolation):
            validate_description(changed)

    def test_every_accepted_case_partitions_only_explicit_control_paths(self):
        for case in CASES:
            if not case['accepted']:
                continue
            desc = case['expected']['description']
            request = desc['requested']
            present = {p for p in CONTROL_ORDER if (p in request if '.' not in p else p.split('.')[1] in request.get('thinking',{}))}
            cap = desc['capability_check']
            documented, unverified = set(cap['documented_options']), set(cap['unverified_options'])
            with self.subTest(case=case['id']):
                self.assertFalse(documented & unverified)
                self.assertEqual(documented | unverified, present)
                self.assertEqual(set(desc['omitted_paths']), set(CONTROL_ORDER)-present)
                self.assertEqual(set(desc['omitted']), set(OPTION_ORDER)-request.keys())
                self.assertEqual(bool(unverified), 'kimi.unverified_capabilities' in case['expected']['diagnostic_codes'])
                for key in ('service_verified', 'effective_defaults_resolved', 'alias_resolved'):
                    self.assertIs(cap[key], False)

    def test_documented_verification_patterns_select_real_modules(self):
        doc = (ROOT / 'docs/PROVIDER-KIMI-GRAMMAR.md').read_text(encoding='utf-8')
        commands = [shlex.split(line) for line in doc.splitlines() if line.startswith('python3 -B')]
        self.assertEqual(len(commands), 5)
        for argv in commands:
            self.assertEqual(argv[:4], ['python3', '-B', '-S', 'scripts/test.py'])
            pattern = argv[argv.index('--pattern') + 1]
            with self.subTest(pattern=pattern):
                self.assertTrue(list((ROOT / 'tests').glob(pattern)), 'documented check must select tests')

    def test_documentation_links_the_same_contract_and_future_ownership(self):
        doc = (ROOT / 'docs/PROVIDER-KIMI-GRAMMAR.md').read_text(encoding='utf-8')
        for literal in ('20.01', '20.02', '20.03', PROFILE['description_schema'], PROFILE['capability_revision'],
                        'thinking.keep', 'unknown_model_policy', 'unverified_capabilities', 'code-messages'):
            self.assertIn(literal, doc)
        self.assertIn('PROVIDER-KIMI-GRAMMAR.md', (ROOT / 'docs/README.md').read_text(encoding='utf-8'))
        self.assertIn('sources.json', (FIXTURES / 'README.md').read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
