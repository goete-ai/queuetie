"""Executable contract fixtures for 13.01; runtime storage is a later task.

These tests qualify the specification and its independent test-only reference.
Production parser coverage reuses the same raw corpus in
`test_model_override_storage.py` without translating away malformed source JSON.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path
import unittest

from model_override_contract import (
    BLANK_CODEPOINTS, ContractViolation, FIXTURES, PROFILE, comment_for,
    decode_metadata, inspect_override, unit_summary,
)

ROOT = Path(__file__).resolve().parents[1]
CORPUS = json.loads((FIXTURES / 'cases.json').read_text(encoding='utf-8'))
CASES = CORPUS['cases']


def metadata(spec='opaque', provider='example'):
    return {'requires': [], 'after': [], 'priority': 100, 'unit': None,
            'model_override': {'provider': provider, 'spec': spec}}


class ModelOverrideContractTests(unittest.TestCase):
    def test_fixture_identity_and_mandatory_categories(self):
        self.assertEqual(PROFILE['fixture_schema'], 1)
        self.assertEqual(CORPUS['fixture_schema'], 1)
        self.assertEqual(PROFILE['contract_id'], CORPUS['contract_id'])
        self.assertEqual(PROFILE['owner_task'], '13.01')
        self.assertEqual(PROFILE['provider_pattern'], '[a-z][a-z0-9_-]{0,63}')
        self.assertEqual(PROFILE['spec_max_utf8_bytes'], 16384)
        self.assertEqual(PROFILE['required_pair_keys'], ['provider', 'spec'])
        self.assertFalse(PROFILE['stored_null_allowed'])
        self.assertIsNone(PROFILE['absent_inspection_value'])
        self.assertEqual(PROFILE['absent_semantics'], 'delegate')
        self.assertFalse(PROFILE['inheritance'])
        self.assertFalse(PROFILE['provider_resolution_required_for_structure'])
        self.assertFalse(PROFILE['persist_derived_description'])
        self.assertEqual(len({case['id'] for case in CASES}), len(CASES))
        self.assertGreaterEqual(len(CASES), 80)
        self.assertLessEqual({'absent', 'complete', 'partial', 'null', 'extra_key',
                              'wrong_type', 'boundary', 'preservation', 'json_boundary'},
                             {case['category'] for case in CASES})

    def test_accepted_contract_fixtures(self):
        for case in CASES:
            if not case['accepted']:
                continue
            with self.subTest(case=case['id']):
                value = decode_metadata(case['metadata_json'])
                self.assertEqual(inspect_override(value), case['inspection'])
                if case['inspection'] is not None:
                    self.assertEqual(len(value['model_override']['spec'].encode('utf-8')),
                                     case['spec_utf8_bytes'])

    def test_rejected_contract_fixtures(self):
        for case in CASES:
            if case['accepted']:
                continue
            with self.subTest(case=case['id']):
                with self.assertRaises(ContractViolation) as caught:
                    inspect_override(decode_metadata(case['metadata_json']))
                self.assertEqual(caught.exception.reason, case['reason'])
                self.assertEqual(caught.exception.field, case['field'])

    def test_no_fixture_coercion_or_mutation(self):
        for case in CASES:
            if not case['accepted']:
                continue
            value = decode_metadata(case['metadata_json'])
            before = copy.deepcopy(value)
            result = inspect_override(value)
            self.assertEqual(value, before, case['id'])
            if result is not None:
                result['spec'] = 'changed by consumer'
                self.assertEqual(value, before, case['id'])

    def test_absent_does_not_insert_null_in_storage(self):
        value = {'requires': [], 'after': [], 'priority': 100, 'unit': None}
        self.assertIsNone(inspect_override(value))
        self.assertNotIn('model_override', value)
        self.assertNotIn('model_override', comment_for(value))
        self.assertEqual(json.loads(json.dumps({'model_override': inspect_override(value)})),
                         {'model_override': None})

    def test_provider_identifier_boundaries_and_all_ascii_characters(self):
        self.assertIsNotNone(inspect_override(metadata(provider='a' * 64)))
        for code in range(128):
            char = chr(code)
            value = metadata(provider='a' + char)
            allowed = 'a' <= char <= 'z' or '0' <= char <= '9' or char in '_-'
            with self.subTest(code=code):
                if allowed:
                    self.assertEqual(inspect_override(value)['provider'], 'a' + char)
                else:
                    with self.assertRaises(ContractViolation):
                        inspect_override(value)
        for provider in ('1a', '_a', '-a', 'a' * 65, 'é', 'a\n'):
            with self.subTest(provider=repr(provider)), self.assertRaises(ContractViolation):
                inspect_override(metadata(provider=provider))

    def test_nonblank_uses_explicit_frozen_codepoints(self):
        expected = set(range(9, 14)) | set(range(28, 33)) | set(range(0x2000, 0x200B))
        expected |= {0x85, 0xA0, 0x1680, 0x2028, 0x2029, 0x202F, 0x205F, 0x3000}
        self.assertEqual(BLANK_CODEPOINTS, expected)
        for point in expected:
            text = chr(point) * 2
            with self.subTest(point=hex(point)), self.assertRaises(ContractViolation) as caught:
                inspect_override(metadata(text))
            self.assertEqual(caught.exception.reason, 'spec_blank')
            self.assertEqual(inspect_override(metadata(text + 'x' + text))['spec'], text + 'x' + text)
        # No normalization, grapheme/visible-glyph count, or later Unicode database
        # decides whether an opaque provider language can accept these characters.
        for text in ('\u200b', '\ufeff', '\x01'):
            self.assertEqual(inspect_override(metadata(text))['spec'], text)

    def test_only_nul_and_surrogates_are_rejected_spec_codepoints(self):
        self.assertEqual(PROFILE['rejected_spec_codepoint_ranges'], [[0, 0], [0xD800, 0xDFFF]])
        for point in (0, *range(0xD800, 0xE000)):
            with self.subTest(point=hex(point)), self.assertRaises(ContractViolation) as caught:
                inspect_override(metadata('x' + chr(point)))
            self.assertEqual(caught.exception.reason, 'spec_codepoint')

    def test_remaining_c0_del_c1_controls_are_preserved_and_escaped(self):
        for point in (*range(1, 32), *range(127, 160)):
            value = metadata('x' + chr(point) + 'y')
            comment = comment_for(value)
            with self.subTest(point=hex(point)):
                self.assertNotIn(chr(point), comment)
                self.assertEqual(decode_metadata(comment[11:-4]), value)
                self.assertEqual(inspect_override(value)['spec'], 'x' + chr(point) + 'y')

    def test_line_separators_format_characters_and_noncharacters_are_escaped(self):
        for point in (0x2028, 0x2029, 0x202E, 0x2066, 0xFEFF, 0xFFFE, 0xFFFF, 0x10FFFF):
            value = metadata('x' + chr(point))
            comment = comment_for(value)
            with self.subTest(point=hex(point)):
                self.assertTrue(comment.isascii())
                self.assertNotIn(chr(point), comment)
                self.assertEqual(decode_metadata(comment[11:-4]), value)

    def test_surrogate_pair_escape_decodes_to_scalar_before_byte_count(self):
        value = decode_metadata(r'{"model_override":{"provider":"example","spec":"\ud83e\udde0"}}')
        self.assertEqual(inspect_override(value)['spec'], '🧠')
        self.assertEqual(len(inspect_override(value)['spec'].encode('utf-8')), 4)
        self.assertEqual(decode_metadata(comment_for(value)[11:-4]), value)

    def test_byte_limit_is_decoded_utf8_not_characters(self):
        for char in ('x', 'é', '模', '🧠'):
            width = len(char.encode('utf-8'))
            text = char * (16384 // width) + 'x' * (16384 % width)
            with self.subTest(width=width):
                self.assertEqual(len(text.encode('utf-8')), 16384)
                self.assertEqual(inspect_override(metadata(text))['spec'], text)
                with self.assertRaises(ContractViolation) as caught:
                    inspect_override(metadata(text + 'x'))
                self.assertEqual(caught.exception.reason, 'spec_size')

    def test_json_escape_expansion_does_not_consume_raw_spec_budget(self):
        value = metadata('<' * 16384)
        comment = comment_for(value)
        self.assertGreater(len(comment.encode('ascii')), 6 * 16384)
        self.assertEqual(inspect_override(decode_metadata(comment[11:-4])), value['model_override'])

    def test_line_endings_bom_and_final_newline_remain_data(self):
        for text in ('x\n', 'x\r\n', 'x\r', '\ufeffx', '\tx\t', 'x\n\r\n\ry'):
            value = metadata(text)
            with self.subTest(text=repr(text)):
                self.assertEqual(inspect_override(value)['spec'].encode('utf-8'), text.encode('utf-8'))
                self.assertEqual(decode_metadata(comment_for(value)[11:-4]), value)

    def test_comment_cannot_escape_into_markdown_structure(self):
        text = '-->\n<!-- task: {"x":1} -->\n<a id="todo-99-01"></a>\n' \
               '## 99 — Injected\n```\n- [ ] **99.01 — Not an item**\n"\\'
        value = metadata(text)
        comment = comment_for(value)
        self.assertEqual(comment.count('<!--'), 1)
        self.assertEqual(comment.count('-->'), 1)
        self.assertNotIn('<', comment[11:-4])
        self.assertNotIn('>', comment[11:-4])
        self.assertNotIn('\n', comment)
        self.assertNotIn('\r', comment)
        self.assertEqual(decode_metadata(comment[11:-4]), value)

    def test_all_accepted_fixtures_have_idempotent_safe_comment_examples(self):
        for case in CASES:
            if not case['accepted']:
                continue
            with self.subTest(case=case['id']):
                value = decode_metadata(case['metadata_json'])
                comment = comment_for(value)
                for _ in range(3):
                    self.assertTrue(comment.isascii())
                    self.assertEqual(comment.count('<!--'), 1)
                    self.assertEqual(comment.count('-->'), 1)
                    decoded = decode_metadata(comment[11:-4])
                    self.assertEqual(decoded, value)
                    self.assertEqual(comment_for(decoded), comment)

    def test_canonical_unicode_and_raw_newline_spellings_are_distinct(self):
        for left, right in [('café', 'cafe\u0301'), ('x\n', 'x\r\n'), (' x', 'x'), ('x ', 'x')]:
            with self.subTest(left=repr(left), right=repr(right)):
                a, b = inspect_override(metadata(left)), inspect_override(metadata(right))
                self.assertNotEqual(a, b)
                self.assertEqual(unit_summary([a, b])['status'], 'conflict')

    def test_json_source_escape_spellings_can_decode_to_the_same_request(self):
        plain = decode_metadata('{"model_override":{"provider":"example","spec":"café"}}')
        escaped = decode_metadata(r'{"model_override":{"provider":"example","spec":"caf\u00e9"}}')
        self.assertEqual(inspect_override(plain), inspect_override(escaped))

    def test_unknown_provider_remains_structurally_valid_without_resolution(self):
        value = metadata('invented grammar that a real plugin may reject', 'unknown-local')
        self.assertEqual(inspect_override(value), value['model_override'])
        self.assertNotIn('model_resolution', value)
        self.assertNotIn('description', value['model_override'])

    def test_complete_pair_replacement_and_clear_have_no_partial_intermediate(self):
        original = metadata('old-spec', 'old-provider')
        replacement = copy.deepcopy(original)
        replacement['model_override'] = {'provider': 'new-provider', 'spec': 'new-spec'}
        self.assertEqual(inspect_override(replacement), {'provider': 'new-provider', 'spec': 'new-spec'})
        self.assertEqual(original['model_override'], {'provider': 'old-provider', 'spec': 'old-spec'})
        replacement.pop('model_override')
        self.assertIsNone(inspect_override(replacement))
        replacement.pop('model_override', None)
        self.assertNotIn('model_override', replacement)


class ModelExecutorContractTests(unittest.TestCase):
    def test_delegate_with_no_explicit_requests(self):
        self.assertEqual(unit_summary([None, None]), {'status': 'delegate', 'model_override': None})

    def test_uniform_exact_pairs(self):
        pair = inspect_override(metadata())
        self.assertEqual(unit_summary([pair, dict(pair)]), {'status': 'uniform', 'model_override': pair})
        self.assertEqual(unit_summary([pair])['status'], 'uniform')

    def test_mixed_never_assigns_the_explicit_request_to_delegate(self):
        pair = inspect_override(metadata())
        members = [pair, None, dict(pair)]
        before = copy.deepcopy(members)
        self.assertEqual(unit_summary(members), {'status': 'mixed', 'model_override': None})
        self.assertEqual(members, before)

    def test_conflict_has_precedence_over_mixed(self):
        a, b = inspect_override(metadata('a')), inspect_override(metadata('b'))
        for members in ([a, b], [None, a, b], [b, None, a]):
            self.assertEqual(unit_summary(members), {'status': 'conflict', 'model_override': None})

    def test_provider_identity_is_part_of_exact_pair(self):
        a, b = inspect_override(metadata(provider='a')), inspect_override(metadata(provider='b'))
        self.assertEqual(unit_summary([a, b])['status'], 'conflict')

    def test_uniform_result_is_detached(self):
        pair = inspect_override(metadata())
        result = unit_summary([pair])
        result['model_override']['spec'] = 'changed'
        self.assertEqual(pair['spec'], 'opaque')

    def test_empty_work_unit_is_not_a_delegating_task(self):
        with self.assertRaises(ValueError):
            unit_summary([])

    def test_contract_reference_has_no_production_dependency(self):
        import ast
        tree = ast.parse((ROOT / 'tests/model_override_contract.py').read_text(encoding='utf-8'))
        imports = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imports.extend(alias.name.split('.')[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                imports.append((node.module or '').split('.')[0])
        self.assertLessEqual(set(imports), {'__future__', 'json', 'math', 'pathlib', 're', 'typing'})
        self.assertFalse(any(name in {'queuetie', 'subprocess', 'importlib'} for name in imports))

    def test_normative_documents_and_profile_remain_linked(self):
        spec = (ROOT / 'docs/MODEL-OVERRIDES.md').read_text(encoding='utf-8')
        executor = (ROOT / 'docs/MODEL-EXECUTOR-CONTRACT.md').read_text(encoding='utf-8')
        for literal in ('queuetie.model-override.v1', '[a-z][a-z0-9_-]{0,63}',
                        '16,384', 'U+0000', 'U+D800', 'U+DFFF', '13.02',
                        'contract.json', 'cases.json', 'MODEL-EXECUTOR-CONTRACT.md'):
            self.assertIn(literal, spec)
        for literal in ('delegate', 'uniform', 'mixed', 'conflict', 'not_applicable',
                        'unchecked', 'unvalidated', 'invalid', 'plugin_error', 'MODEL-OVERRIDES.md'):
            self.assertIn(literal, executor)
        self.assertIn('test-only', spec)
        # 22.06 reconciles the pre-provider stage with delivered integration.
        # Preserve the normative storage/executor assertions above and require
        # current contracts without reviving an old-reader or execution promise.
        for document in (spec, executor):
            self.assertIn('NATIVE-MODELS.md', document)
            self.assertIn('unmodified', document)
            self.assertIn('0.20.1', document)
            self.assertNotIn('not yet implemented', document)
        self.assertIn('strict model/unit checks', spec)
        self.assertIn('none is a model executor', executor)


if __name__ == '__main__':
    unittest.main()
