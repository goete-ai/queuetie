"""Task 21.01 specification checks, not runtime/installed provider qualification.

All literal fixture rows are replayed as subtests. They are not service requests
or a replacement for task 21.02's public-plugin implementation checks.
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

import deepseek_grammar_contract as reference
from deepseek_grammar_contract import (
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
SOURCES = {source['id']: source for source in SOURCE_RECORD['sources']}
IDENTITY = PluginIdentity(1, 'deepseek', 'contract-fixture-1', PROFILE['description_schema'])


def spec(model='deepseek-flash', **options):
    return json.dumps({'model': model, **options}, ensure_ascii=True, separators=(',', ':'))


def result(model='deepseek-flash', **options):
    return interpret_spec(spec(model, **options), config={})


class ForbiddenEnvironment(Mapping):
    def __getitem__(self, key):
        raise AssertionError('Interpretation read ambient environment.')

    def __iter__(self):
        raise AssertionError('Interpretation enumerated ambient environment.')

    def __len__(self):
        raise AssertionError('Interpretation inspected ambient environment.')


class DeepSeekGrammarContractTests(unittest.TestCase):
    def assert_code(self, raw, code, *, config=None, kind='model_spec'):
        with self.assertRaises(ContractViolation) as caught:
            interpret_spec(raw, config={} if config is None else config)
        self.assertEqual(caught.exception.code, 'deepseek.' + code)
        self.assertEqual(caught.exception.kind, kind)
        self.assertEqual(str(caught.exception), 'deepseek.' + code)
        self.assertFalse(hasattr(caught.exception, 'description'))

    def test_versions_scope_and_literal_coverage(self):
        self.assertEqual(PROFILE['owner_task'], '21.01')
        self.assertEqual(PROFILE['provider_id'], 'deepseek')
        self.assertEqual(PROFILE['provider_api_version'], 1)
        self.assertEqual(PROFILE['grammar_version'], 1)
        self.assertEqual(PROFILE['surface'], 'chat-completions')
        self.assertEqual(PROFILE['runtime_provider_implemented_by'], '21.02')
        self.assertEqual(PROFILE['installed_workflows_owned_by'], '21.03')
        self.assertFalse(hasattr(reference, 'plugin'))
        self.assertFalse(hasattr(reference, 'PLUGIN'))
        for key in ('fixture_schema', 'grammar_version', 'description_schema', 'capability_revision'):
            self.assertEqual(PROFILE[key], CORPUS[key])
        self.assertEqual(KNOWLEDGE['revision'], 'deepseek-capabilities-2026-10-06.3')
        self.assertEqual(KNOWLEDGE['revision'], PROFILE['capability_revision'])
        self.assertEqual(SOURCE_RECORD['review_revision'], KNOWLEDGE['revision'])
        self.assertEqual(DESCRIPTION_SCHEMA['$id'], 'urn:queuetie:deepseek:model:v1')
        self.assertEqual(len(CASES), 396)
        self.assertEqual(sum(case['accepted'] for case in CASES), 143)
        self.assertEqual(len({case['id'] for case in CASES}), len(CASES))
        self.assertLessEqual({'bare', 'structured', 'omission', 'explicit-default', 'thinking',
                             'effort', 'effort-alias', 'model-alias', 'historical-alias',
                             'unknown-model', 'strict-unknown', 'malformed', 'wrong-type',
                             'duplicate', 'unknown-option', 'unsupported-option', 'cross-field',
                             'unsupported-combination', 'whitespace-unicode', 'boundary',
                             'config', 'precedence'}, {case['category'] for case in CASES})
        for case in CASES:
            self.assertEqual(set(case), {'id', 'category', 'raw_spec', 'config', 'native_input_valid',
                                         'accepted', 'source_ids', 'rationale', 'expected'})
            self.assertTrue(case['rationale'], case['id'])

    def test_replay_every_literal_description_warning_and_error(self):
        for case in CASES:
            with self.subTest(case=case['id']):
                if case['accepted']:
                    actual = interpret_spec(case['raw_spec'], config=case['config'])
                    self.assertEqual(actual.description, case['expected']['description'])
                    self.assertEqual(list(actual.diagnostic_codes), case['expected']['diagnostic_codes'])
                    validate_description(actual.description)
                    self.assertEqual(json.loads(json.dumps(actual.description, allow_nan=False)), actual.description)
                else:
                    with self.assertRaises(ContractViolation) as caught:
                        interpret_spec(case['raw_spec'], config=case['config'])
                    self.assertEqual(caught.exception.kind, case['expected']['error_kind'])
                    self.assertEqual(caught.exception.code, case['expected']['code'])

    def test_every_declared_error_warning_and_uncertainty_has_a_fixture(self):
        for kind, key in (('model_spec', 'model_error_codes'), ('provider_config', 'config_error_codes')):
            self.assertEqual({case['expected']['code'] for case in CASES if not case['accepted']
                              and case['expected']['error_kind'] == kind}, set(PROFILE[key]))
        self.assertEqual({code for case in CASES if case['accepted']
                          for code in case['expected']['diagnostic_codes']}, set(PROFILE['warning_codes']))
        self.assertEqual({item for case in CASES if case['accepted']
                          for item in case['expected']['description']['capability_check']['uncertainties']},
                         set(PROFILE['uncertainty_ids']))

    def test_primary_source_review_is_dated_attributed_and_not_a_vendor_pin(self):
        self.assertEqual(set(SOURCES), {'deepseek-first-call', 'deepseek-chat',
                                      'deepseek-thinking-zh', 'deepseek-models-zh',
                                      'deepseek-thinking-en', 'deepseek-models-en',
                                      'deepseek-changelog'})
        self.assertEqual(len(SOURCES), len(SOURCE_RECORD['sources']))
        verified = {key for key, source in SOURCES.items()
                    if source['verification_status'] == 'verified'}
        self.assertEqual(verified, set(SOURCES) - {'deepseek-thinking-zh', 'deepseek-thinking-en'})
        for source in SOURCES.values():
            with self.subTest(source=source['id']):
                if source['id'] in verified:
                    self.assertEqual(date.fromisoformat(source['retrieved_on_utc']), date(2026, 10, 6))
                    self.assertEqual(source['retrieval_method'], 'web.open')
                    self.assertTrue(source['facts'])
                    self.assertEqual(source['review_receipt']['request_id'],
                                     '626ac547-dae4-4b6a-8a9d-8134befd5049')
                    self.assertTrue(source['review_receipt']['relevant_lines'])
                else:
                    self.assertEqual(source['verification_status'], 'unverified')
                    self.assertIsNone(source['retrieved_on_utc'])
                    self.assertEqual(source['retrieval_method'], 'retained-rejected-context')
                    self.assertEqual(source['facts'], [])
                    self.assertTrue(source['retained_claims'])
                    self.assertTrue(source['retrieval_failure'])
                self.assertIsNone(source['source_revision'])
                self.assertIsNone(source['page_last_updated'])
                self.assertIn('No immutable source revision', source['revision_status'])
                self.assertIn('no service', source['observation_scope'])
                for key in ('section', 'uncertainties'):
                    self.assertTrue(source[key])
                for key in ('requested_url', 'resolved_url'):
                    url = urlsplit(source[key])
                    self.assertEqual(url.scheme, 'https')
                    self.assertEqual(url.netloc, 'api-docs.deepseek.com')
        self.assertTrue(SOURCE_RECORD['limitations'])
        self.assertIn('timed out', ' '.join(SOURCE_RECORD['limitations']))
        self.assertIn('ultra', ' '.join(SOURCES['deepseek-chat']['uncertainties']))
        self.assertEqual(SOURCES['deepseek-thinking-zh']['language'], 'zh-CN')
        for table in ('models', 'historical_aliases', 'profiles'):
            for row in KNOWLEDGE[table].values():
                self.assertTrue(row['source_ids'])
                self.assertLessEqual(set(row['source_ids']), set(SOURCES))
                if table != 'historical_aliases':
                    self.assertLessEqual(set(row['source_ids']), verified)
                else:
                    self.assertEqual(row['announced_discontinuation_date'], '2026-07-24')
                    self.assertEqual(row['historical_evidence_status'], 'verified-announcement-only')
                    self.assertEqual(row['current_routing'], 'unverified')
                    self.assertLessEqual(set(row['source_ids']), verified)
        for row in KNOWLEDGE['profiles'].values():
            for value in row['documented_defaults'].values():
                self.assertIn(value['source'], verified)
        for case in CASES:
            self.assertLessEqual(set(case['source_ids']), set(SOURCES))
            if case['accepted'] and set(case['source_ids']) - verified:
                description = case['expected']['description']
                # A known model can carry an unverified option. Require the
                # exact retained-guide uncertainty instead of promoting it.
                self.assertEqual(description['requested']['reasoning_effort'], 'ultra')
                self.assertEqual(description['capability_check']['unverified_options'], ['reasoning_effort'])
                self.assertNotIn('reasoning_effort', description['capability_check']['documented_options'])
                self.assertIn('ultra-absent-from-chat-reference',
                              description['capability_check']['uncertainties'])
                self.assertIn('deepseek.documentation_gap', case['expected']['diagnostic_codes'])
                self.assertIs(description['capability_check']['service_verified'], False)
        guide_evidence = KNOWLEDGE['profiles']['reviewed-chat']['guide_only_effort_aliases_evidence']
        self.assertEqual(guide_evidence['status'], 'retained-unverified')
        self.assertEqual(set(guide_evidence['source_ids']), set(SOURCES) - verified)
        self.assertEqual(SOURCES['deepseek-chat']['language'], 'zh-CN')
        self.assertEqual(SOURCES['deepseek-changelog']['language'], 'zh-CN')

    def test_native_validity_is_independent_of_provider_grammar_and_configuration(self):
        for case in CASES:
            pair = {'provider': 'deepseek', 'spec': case['raw_spec']}
            with self.subTest(case=case['id']):
                if case['native_input_valid']:
                    validate_model_override(pair)
                else:
                    with self.assertRaises(TaskError):
                        validate_model_override(pair)
        self.assertTrue(any(c['native_input_valid'] and not c['accepted'] for c in CASES))

    def test_omission_and_explicit_defaults_are_never_coalesced(self):
        requests = ({}, {'thinking': {'type': 'enabled'}}, {'reasoning_effort': 'high'},
                    {'thinking': {'type': 'enabled'}, 'reasoning_effort': 'high'},
                    {'reasoning_effort': 'none'}, {'thinking': {'type': 'disabled'}})
        raws = set()
        for options in requests:
            checked = result(**options).description
            raws.add(checked['raw_spec'])
            self.assertEqual(checked['requested'], {'model': 'deepseek-flash', **options})
            self.assertEqual(checked['omitted'], [k for k in OPTION_ORDER if k not in options])
            self.assertEqual(checked['documented_defaults'], KNOWLEDGE['profiles']['reviewed-chat']['documented_defaults'])
            self.assertFalse(checked['capability_check']['effective_defaults_resolved'])
        self.assertEqual(len(raws), len(requests))
        self.assertNotIn('thinking', result(reasoning_effort='none').description['requested'])
        self.assert_code(spec(thinking=None), 'option_type')
        self.assert_code(spec(thinking={}), 'missing_thinking_type')
        self.assert_code(spec(thinking='enabled'), 'option_type')
        self.assert_code(spec(reasoning_effort=None), 'option_type')

    def test_current_model_and_effort_aliases_are_literal_and_not_expanded(self):
        for model in ('deepseek-v4-flash', 'deepseek-v4-flash-vision-exp'):
            for effort, mapped in (('minimal', 'low'), ('medium', 'high'), ('xhigh', 'high')):
                checked = result(model, reasoning_effort=effort)
                self.assertEqual(checked.description['requested'], {'model': model, 'reasoning_effort': effort})
                self.assertEqual(KNOWLEDGE['profiles']['reviewed-chat']['effort_aliases'][effort], mapped)
                self.assertEqual(checked.diagnostic_codes, ('deepseek.model_alias', 'deepseek.effort_alias'))
                self.assertFalse(checked.description['capability_check']['alias_resolved'])
                self.assertNotIn('resolved_model', checked.description)
                self.assertNotIn('effective_effort', checked.description)

    def test_guide_only_ultra_is_not_promoted_to_verified_endpoint_support(self):
        for model in KNOWLEDGE['models']:
            checked = result(model, thinking={'type': 'enabled'}, reasoning_effort='ultra')
            cap = checked.description['capability_check']
            self.assertEqual(cap['documented_options'], ['thinking.type'])
            self.assertEqual(cap['unverified_options'], ['reasoning_effort'])
            self.assertEqual(cap['uncertainties'], ['ultra-absent-from-chat-reference'])
            self.assertIn('deepseek.documentation_gap', checked.diagnostic_codes)
            self.assertIn('deepseek.unverified_capabilities', checked.diagnostic_codes)
            self.assertEqual(checked.description['requested']['reasoning_effort'], 'ultra')

    def test_contradictory_controls_are_a_local_rule_not_guessed_vendor_precedence(self):
        self.assertIn('not a service', KNOWLEDGE['local_cross_field_policy']['basis'])
        for model in (*KNOWLEDGE['models'], 'deepseek-future-2099', 'deepseek-chat'):
            for effort in PROFILE['effort_values']:
                matching = 'disabled' if effort == 'none' else 'enabled'
                opposing = 'enabled' if effort == 'none' else 'disabled'
                checked = result(model, thinking={'type': matching}, reasoning_effort=effort)
                self.assertEqual(checked.description['requested']['thinking']['type'], matching)
                self.assert_code(spec(model, thinking={'type': opposing}, reasoning_effort=effort), 'conflicting_controls')

    def test_historical_aliases_have_no_current_profile_or_mode_defaults(self):
        for model in ('deepseek-chat', 'deepseek-reasoner'):
            self.assertNotIn(model, KNOWLEDGE['models'])
            self.assertEqual(KNOWLEDGE['historical_aliases'][model]['current_routing'], 'unverified')
            for mode in ('enabled', 'disabled'):
                checked = result(model, thinking={'type': mode})
                self.assertEqual(checked.description['documented_defaults'], {})
                cap = checked.description['capability_check']
                self.assertEqual(cap['model_status'], 'unknown')
                self.assertEqual(cap['identity_kind'], 'historical-alias')
                self.assertEqual(cap['documented_options'], [])
                self.assertEqual(cap['unverified_options'], ['thinking.type'])
                self.assertEqual(cap['uncertainties'], ['historical-alias-current-routing-unverified'])
                self.assertEqual(checked.diagnostic_codes, ('deepseek.historical_alias', 'deepseek.unknown_model',
                                                          'deepseek.unverified_capabilities'))
            self.assert_code(model, 'unknown_model', config={'unknown_model_policy': 'reject'})

    def test_unknown_policy_does_not_infer_from_prefix_case_or_marketing_names(self):
        for name in ('deepseek-flash-20990101', 'deepseek-v4-pro-0813', 'DeepSeek-V4.1-Flash',
                     'DEEPSEEK-FLASH', 'latest', 'default'):
            checked = result(name, thinking={'type': 'enabled'}, reasoning_effort='max')
            cap = checked.description['capability_check']
            self.assertEqual(cap['model_status'], 'unknown')
            self.assertEqual(cap['documented_options'], [])
            self.assertEqual(cap['unverified_options'], list(CONTROL_ORDER))
            self.assertEqual(checked.description['documented_defaults'], {})
            self.assert_code(spec(name), 'unknown_model', config={'unknown_model_policy': 'reject'})
            self.assert_code(spec(name, thinkng='enabled'), 'unknown_option')

    def test_excluded_api_message_and_transport_options_are_not_passthrough(self):
        for model in ('deepseek-flash', 'future-2099'):
            for key in PROFILE['excluded_options']:
                with self.subTest(model=model, key=key):
                    self.assert_code(spec(model, **{key: 'arbitrary data'}), 'unsupported_option')
        for key in ('budget_tokens', 'keep', 'reasoning_content'):
            self.assert_code(spec(thinking={'type': 'enabled', key: True}), 'unknown_option')
        self.assert_code(spec(temperature_typo=1), 'unknown_option')

    def test_bounds_reserved_scalar_dispatch_and_brackets_in_strings(self):
        self.assert_code('a' * 257, 'model_identifier')
        self.assert_code('deepseek-flash' + ' ' * 16384, 'spec_too_large')
        self.assert_code('é' * 8193, 'spec_too_large')
        self.assert_code('0', 'object_required')
        self.assert_code('null', 'object_required')
        self.assertEqual(result('null').description['requested']['model'], 'null')
        self.assertEqual(interpret_spec('01', config={}).description['requested']['model'], '01')
        self.assert_code(spec('[' * 30), 'model_identifier')
        self.assert_code(spec(thinking={'type': '"' + '[' * 30}), 'thinking_value')
        self.assert_code(spec(thinking={'type': 'enabled', 'x': '[' * 30}), 'unknown_option')

    def test_config_is_explicit_strict_non_secret_and_detached(self):
        settings = MappingProxyType({'unknown_model_policy': 'reject'})
        self.assertEqual(interpret_spec('deepseek-flash', config=settings).description['requested'],
                         {'model': 'deepseek-flash'})
        self.assert_code('deepseek-flash', 'unknown_config', config={1: 'warn'}, kind='provider_config')
        for config in ({'api_key': 'not-a-credential'}, {'unknown_model_policy': 'WARN'}):
            before = deepcopy(config)
            with self.assertRaises(ContractViolation):
                interpret_spec('deepseek-flash', config=config)
            self.assertEqual(config, before)
        self.assert_code(None, 'unknown_config', config={'typo': True}, kind='provider_config')

    def test_repeated_interpretations_are_detached_and_deterministic(self):
        before = deepcopy(KNOWLEDGE)
        checked = result(thinking={'type': 'enabled'})
        checked.description['requested']['thinking']['type'] = 'disabled'
        checked.description['documented_defaults']['reasoning_effort']['value'] = 'max'
        checked.description['capability_check']['documented_options'].clear()
        again = result(thinking={'type': 'enabled'})
        self.assertEqual(again.description['requested']['thinking'], {'type': 'enabled'})
        self.assertEqual(again.description['documented_defaults']['reasoning_effort']['value'], 'high')
        self.assertEqual(again.description['capability_check']['documented_options'], ['thinking.type'])
        self.assertEqual(KNOWLEDGE, before)
        self.assertEqual(again, result(thinking={'type': 'enabled'}))

    def test_interpretation_is_offline_after_fixed_resource_loading(self):
        # Every guard is exercised positively before checking the corpus.
        guards = ('builtins.open', 'pathlib.Path.read_text', 'pathlib.Path.read_bytes',
                  'pathlib.Path.home', 'os.getenv', 'socket.socket', 'socket.create_connection',
                  'subprocess.Popen', 'os.system', 'urllib.request.urlopen',
                  'http.client.HTTPConnection.connect')
        with ExitStack() as stack:
            for name in guards:
                mock = stack.enter_context(patch(name, side_effect=AssertionError('forbidden side effect: ' + name)))
                with self.assertRaises(AssertionError):
                    mock()
                mock.reset_mock()
            stack.enter_context(patch('os.environ', ForbiddenEnvironment()))
            for case in CASES:
                with self.subTest(case=case['id']):
                    if case['accepted']:
                        actual = interpret_spec(case['raw_spec'], config=case['config'])
                        self.assertEqual(actual.description, case['expected']['description'])
                        self.assertEqual(list(actual.diagnostic_codes), case['expected']['diagnostic_codes'])
                    else:
                        with self.assertRaises(ContractViolation) as caught:
                            interpret_spec(case['raw_spec'], config=case['config'])
                        self.assertEqual(caught.exception.code, case['expected']['code'])

    def test_accepted_descriptions_cross_the_existing_public_result_boundary(self):
        for case in CASES:
            if not case['accepted']:
                continue
            checked = interpret_spec(case['raw_spec'], config=case['config'])
            diagnostics = tuple(Diagnostic(code, 'Offline request evidence only.', 'warning')
                                for code in checked.diagnostic_codes)
            request = {'provider': 'deepseek', 'spec': case['raw_spec']}
            resolution = result_from_plugin(request, IDENTITY, ModelSpecResult(checked.description, diagnostics))
            with self.subTest(case=case['id']):
                self.assertEqual(resolution.status, 'valid')
                envelope = resolution.to_dict()
                self.assertEqual(envelope['model_override'], request)
                interpreted = envelope['model_resolution']
                self.assertEqual(interpreted['description'], case['expected']['description'])
                self.assertEqual([d['code'] for d in interpreted['diagnostics']], case['expected']['diagnostic_codes'])

    def test_model_and_config_errors_have_distinct_public_outcomes(self):
        for error_type, status, reason in ((InvalidModelSpecError, 'invalid', 'invalid_model_spec'),
                                          (InvalidProviderConfigError, 'plugin_error', 'invalid_provider_config')):
            resolution = result_from_exception({'provider': 'deepseek', 'spec': 'deepseek-flash'}, IDENTITY,
                                               error_type('Rejected by local specification.'))
            self.assertEqual((resolution.status, resolution.reason), (status, reason))
            self.assertIsNone(resolution.description)

    def test_description_schema_is_closed_at_every_object_level(self):
        base = result(thinking={'type': 'enabled'}, reasoning_effort='high').description
        for path in ((), ('requested',), ('requested', 'thinking'), ('capability_check',),
                     ('documented_defaults',), ('documented_defaults', 'thinking.type'),
                     ('documented_defaults', 'reasoning_effort')):
            changed = deepcopy(base)
            target = changed
            for part in path:
                target = target[part]
            target['unreviewed'] = 'extra'
            with self.subTest(path=path), self.assertRaises(DescriptionViolation):
                validate_description(changed)
        for path in ((), ('capability_check',), ('requested', 'thinking'),
                     ('documented_defaults', 'reasoning_effort')):
            original = base
            for part in path:
                original = original[part]
            for key in original:
                changed = deepcopy(base)
                target = changed
                for part in path:
                    target = target[part]
                del target[key]
                with self.subTest(path=path, key=key), self.assertRaises(DescriptionViolation):
                    validate_description(changed)

    def test_literal_false_execution_claims_and_exact_types_are_required(self):
        for key in ('service_verified', 'alias_resolved', 'effective_defaults_resolved'):
            for value in (True, 0, 'false', None):
                changed = result().description
                changed['capability_check'][key] = value
                with self.subTest(key=key, value=value), self.assertRaises(DescriptionViolation):
                    validate_description(changed)
        for value in (True, 0, None, [], {}):
            changed = result(reasoning_effort='high').description
            changed['requested']['reasoning_effort'] = value
            with self.assertRaises(DescriptionViolation):
                validate_description(changed)

    def test_shape_valid_but_false_relational_evidence_is_rejected(self):
        base = result(thinking={'type': 'enabled'}, reasoning_effort='ultra').description
        changes = (
            lambda d: d['requested'].update(model='deepseek-v4-pro'),
            lambda d: d['requested'].update(reasoning_effort='max'),
            lambda d: d.update(form='bare'),
            lambda d: d.update(omitted=['thinking']),
            lambda d: d.update(omitted_paths=['thinking.type']),
            lambda d: d.update(documented_defaults={}),
            lambda d: d['capability_check'].update(revision='unreviewed'),
            lambda d: d['capability_check'].update(identity_kind='unverified'),
            lambda d: d['capability_check'].update(model_status='unknown'),
            lambda d: d['capability_check'].update(documented_options=list(CONTROL_ORDER), unverified_options=[]),
            lambda d: d['capability_check'].update(uncertainties=[]),
        )
        for index, mutate in enumerate(changes):
            changed = deepcopy(base)
            mutate(changed)
            _schema_check(changed, DESCRIPTION_SCHEMA)
            with self.subTest(mutation=index), self.assertRaises(DescriptionViolation):
                validate_description(changed)

    def test_schema_checker_fails_closed_for_unknown_keywords_and_duplicate_arrays(self):
        schema = deepcopy(DESCRIPTION_SCHEMA)
        schema['unexpected_validation_keyword'] = True
        with self.assertRaises(DescriptionViolation):
            _schema_check(result().description, schema)
        schema = deepcopy(DESCRIPTION_SCHEMA)
        schema['properties']['requested']['properties']['model']['format'] = 'unsupported'
        with self.assertRaises(DescriptionViolation):
            _schema_check(result().description, schema)
        changed = result().description
        changed['omitted'].append(changed['omitted'][0])
        with self.assertRaises(DescriptionViolation):
            validate_description(changed)

    def test_every_accepted_case_partitions_only_explicit_controls(self):
        for case in CASES:
            if not case['accepted']:
                continue
            desc = case['expected']['description']
            request = desc['requested']
            present = [p for p in CONTROL_ORDER
                       if ('thinking' in request if p == 'thinking.type' else p in request)]
            cap = desc['capability_check']
            self.assertEqual(set(cap['documented_options']) & set(cap['unverified_options']), set())
            self.assertEqual(set(cap['documented_options']) | set(cap['unverified_options']), set(present))
            self.assertEqual(desc['omitted_paths'], [p for p in CONTROL_ORDER if p not in present])
            self.assertEqual(desc['raw_spec'], case['raw_spec'])
            self.assertEqual(len(case['expected']['diagnostic_codes']), len(set(case['expected']['diagnostic_codes'])))

    def test_documented_examples_and_local_links_are_executable_and_present(self):
        doc = ROOT / 'docs/PROVIDER-DEEPSEEK-GRAMMAR.md'
        text = doc.read_text(encoding='utf-8')
        examples = re.findall(r'```deepseek-spec\n(.*?)\n```', text, flags=re.S)
        self.assertEqual(len(examples), 5)
        for raw in examples:
            validate_description(interpret_spec(raw, config={}).description)
        self.assertIn('deepseek.documentation_gap', interpret_spec(examples[-1], config={}).diagnostic_codes)
        for document in (doc, FIXTURES / 'README.md'):
            contents = document.read_text(encoding='utf-8')
            self.assertIn('python3 -B -S scripts/test.py --pattern test_deepseek_grammar_contract.py', contents)
            for link in re.findall(r'\]\(([^)]+)\)', contents):
                if '://' not in link:
                    self.assertTrue((document.parent / link.split('#', 1)[0]).is_file(), link)
        # The existing design plan is an authoritative, protected input. This
        # specification owns its outbound links, not a backlink in that plan.
        for link in ('[the design plan](MODEL-OVERRIDES-PLAN.md)',
                     '[native request preservation](MODEL-OVERRIDES.md)',
                     '[public API](PROVIDER-API.md)'):
            self.assertIn(link, text)


if __name__ == '__main__':
    unittest.main()
