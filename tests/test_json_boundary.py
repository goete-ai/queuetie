"""Strict parsing is shared by state, policy, and both kinds of catalogue metadata."""
import json
import os
import re
from pathlib import Path
import subprocess
import sys
from unittest import mock
from queuetie.catalogue import read_tasks
from queuetie.errors import TaskError
from queuetie.sequence_ops import change_sequence
from queuetie.storage import decode_json
from test_product import ProductCase, ROOT


class JSONBoundaryTests(ProductCase):
    def test_plain_and_escaped_inputs_preserve_values_and_object_order(self):
        values = [None, True, False, 0, -12, 1.25, -0.0, 1e308, 1e-308,
                  'café 😀', r'literal \ud800 text', {'z': ['café', 2.5], 'a': {'😀': None}}]
        for value in values:
            for ascii_only in (False, True):
                text = json.dumps(value, ensure_ascii=ascii_only)
                for raw in (text, text.encode('utf-8')):
                    with self.subTest(value=value, ascii_only=ascii_only, kind=type(raw)):
                        result = decode_json(raw, 'input')
                        self.assertEqual(result, value)
                        # Preserve insertion order and negative zero as well.
                        self.assertEqual(json.dumps(result), json.dumps(value))

    def test_nested_duplicate_keys_report_the_first_repeated_decoded_key(self):
        for raw in ('{"outer":{"z":0,"a":1,"z":2,"a":3}}',
                    '[{"z":0,"\\u007a":1}]'):
            with self.subTest(raw=raw), self.assertRaisesRegex(TaskError, "duplicate JSON key 'z'"):
                decode_json(raw, 'input')

    def test_all_lone_surrogate_escapes_fail_but_pairs_and_literal_backslashes_survive(self):
        for number in range(0xd800, 0xe000):
            escape = '\\u' + format(number, '04X')
            for raw in ('["' + escape + '"]', '{"' + escape + '":0}'):
                with self.subTest(raw=raw), self.assertRaises(TaskError):
                    decode_json(raw, 'input')
        for raw, value in ((r'"\uD800\uDC00"', '\U00010000'),
                           (r'"\uDBFF\uDFFF"', '\U0010ffff'),
                           (r'"\\ud800"', r'\ud800')):
            self.assertEqual(decode_json(raw, 'input'), value)

    def test_valid_utf8_escapes_numbers_and_duplicate_key_diagnostics(self):
        value = decode_json(b'{"emoji":"\\ud83d\\ude00", "n":123, "f":1.25, "ok":true}', 'input')
        self.assertEqual(value, {'emoji': '\U0001f600', 'n': 123, 'f': 1.25, 'ok': True})
        self.assertEqual(decode_json('{"value":"café"}', 'input'), {'value': 'café'})
        with self.assertRaisesRegex(TaskError, 'duplicate JSON key'):
            decode_json('{"n":1,"n":2}', 'input')

    def test_reject_nonfinite_constants_and_overflow(self):
        for value in ('NaN','Infinity','-Infinity','1e9999','-1e9999'):
            for text in (value, '[' + value + ']', '{"n":' + value + '}'):
                with self.subTest(text=text), self.assertRaisesRegex(TaskError, 'non-finite') as caught:
                    decode_json(text, 'input')
                self.assertEqual(caught.exception.code, 'invalid_data')

    def test_surrogates_in_values_or_keys_fail_as_typed_data_errors(self):
        for text in ('{"value":"\\ud800"}', '{"\\udfff":"x"}', '[{"n":["\\ud800"]}]', '{"value":"\ud800"}'):
            with self.subTest(text=repr(text)), self.assertRaises(TaskError) as caught:
                decode_json(text, 'source.json')
            self.assertEqual(caught.exception.code, 'invalid_data')
            str(caught.exception).encode('utf-8')

    def test_invalid_utf8_and_bom_are_not_silently_normalized(self):
        for raw in (b'\xff', b'\xef\xbb\xbf{}'):
            with self.subTest(raw=raw), self.assertRaises(TaskError):
                decode_json(raw, 'source.json')

    def test_parser_numeric_and_depth_exceptions_are_translated_without_changing_limits(self):
        before = (sys.getrecursionlimit(), sys.get_int_max_str_digits())
        for error in (ValueError('numeric limit'), RecursionError('parser depth')):
            with self.subTest(error=error), mock.patch('queuetie.storage.json.loads', side_effect=error):
                with self.assertRaises(TaskError) as caught:
                    decode_json(b'{}', 'source.json')
                self.assertEqual(caught.exception.code, 'invalid_data')
        self.assertEqual(before, (sys.getrecursionlimit(), sys.get_int_max_str_digits()))

    def test_iterative_postparse_validation_handles_supported_nesting(self):
        for body, expected in (('"valid"', 'valid'), ('"\\ud83d\\ude00"', '😀')):
            value = decode_json('['*200 + body + ']'*200, 'source')
            for _ in range(200):
                value = value[0]
            self.assertEqual(value, expected)

    def test_large_numeric_task_metadata_is_a_structured_cli_error_without_writes(self):
        self.setup_tasks()
        path = self.root/'TASKS.md'
        path.write_text(path.read_text().replace('"priority": 100', '"priority": ' + '9'*1000, 1))
        before = self.files()
        result = subprocess.run([sys.executable, '-m', 'queuetie', 'check', '--json'], cwd=self.root,
                    env=dict(os.environ, PYTHONPATH=str(ROOT/'src'), PYTHONINTMAXSTRDIGITS='640'),
                    text=True, capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, '')
        self.assertEqual(json.loads(result.stderr)['error']['code'], 'invalid_data')
        self.assertNotIn('Traceback', result.stderr)
        self.assertEqual(before, self.files())

    def test_malformed_state_stops_completion_removal_and_status_without_writes(self):
        self.setup_tasks()
        path = self.root/'task-state.json'
        original = path.read_bytes()
        for raw in (b'['*20000 + b']'*20000,
                    re.sub(rb'"schema": [0-9]+', b'"schema": NaN', original, count=1),
                    original.replace(b'"current": null', b'"current": {"task":"01.01","reason":"\\ud800","at_commit":null}')):
            path.write_bytes(raw)
            before = self.files()
            for args in [('status',), ('done','01.01','-m','Do not record'), ('remove','01.01')]:
                result = self.cli(*args, '--json', expected=2)
                self.assertEqual(json.loads(result.stderr)['error']['code'], 'invalid_data')
                self.assertEqual(before, self.files())

    def test_sequence_metadata_uses_same_decoder(self):
        self.setup_tasks()
        change_sequence(self.root, 'add', 'ordered', title='Ordered', items=['01.01'])
        path = self.root/'TASKS.md'; original = path.read_text()
        for value in ('NaN', '"\\ud800"'):
            path.write_text(original.replace('"items": ["01.01"]', '"items": ['+value+']'))
            before = self.files()
            result = self.cli('check','--json',expected=2)
            self.assertEqual(json.loads(result.stderr)['error']['code'], 'invalid_data')
            self.assertEqual(before, self.files())

    def test_policy_uses_same_decoder(self):
        self.setup_tasks()
        path = self.root/'task-policy.json'
        path.write_bytes(b'{"schema":1, "optional_groups":["\\ud800"]}')
        before = self.files()
        result = self.cli('status','--json',expected=2)
        self.assertEqual(json.loads(result.stderr)['error']['code'], 'invalid_data')
        self.assertEqual(before,self.files())

    def test_incoming_metadata_errors_do_not_modify_either_catalogue(self):
        self.setup_tasks()
        incoming=self.root/'incoming.md'
        incoming.write_bytes((self.root/'TASKS.md').read_bytes().replace(b'"priority": 100', b'"priority": 1e9999',1))
        before=self.files()
        result=self.cli('compare',str(incoming),'--json',expected=2)
        self.assertEqual(json.loads(result.stderr)['error']['code'],'invalid_data')
        self.assertEqual(before,self.files())
