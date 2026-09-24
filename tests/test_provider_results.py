"""Hostile strict-JSON/SDK values and all typed local resolution outcomes."""
from __future__ import annotations

import ast
from dataclasses import FrozenInstanceError
from decimal import Decimal
import json
from pathlib import Path
import subprocess
import sys
from types import MappingProxyType
import unittest

from queuetie.provider_api import (Diagnostic, ModelSpecResult, InvalidModelSpecError,
                                  InvalidProviderConfigError)
from queuetie.provider_contract import PluginIdentity
from queuetie.provider_json import (ResultBoundaryError, RESULT_MAX_BYTES, INTEGER_MAX_DIGITS,
    encode_json_object, decode_json_object)
from queuetie.provider_results import (ModelResolution, OUTCOME_REASONS, result_from_plugin,
    result_from_exception, render_resolution, validate_diagnostics,
    DIAGNOSTIC_MAX_COUNT, DIAGNOSTIC_MAX_UTF8_BYTES)

PAIR = {'provider': 'example', 'spec': '\ufeff  model 🧠 café\r\n\t${HOME}<!-- -->\x1b\u202e'}
IDENTITY = PluginIdentity(1, 'example', '2.4.0+data.7', 'example.model.v3')


def accepted(description=None, diagnostics=()):
    return result_from_plugin(PAIR, IDENTITY, ModelSpecResult(
        {'model': 'fixture'} if description is None else description, diagnostics))


def nested(containers):
    value = {}
    for _ in range(containers - 1):
        value = {'x': value}
    return value


class StrictProviderJSONTests(unittest.TestCase):
    def assert_bad(self, code, function, *args, **kwargs):
        with self.assertRaises(ResultBoundaryError) as caught:
            function(*args, **kwargs)
        self.assertEqual(caught.exception.code, code)
        self.assertTrue(str(caught.exception).isascii())
        return caught.exception

    def test_all_exact_json_types_round_trip_and_sort_deterministically(self):
        value = {'z': [None, True, False, 0, -1, 1.25, -0.0, 'é🧠\x00\r\n'], 'a': {'nested': []}}
        result = encode_json_object(value)
        self.assertEqual(result, encode_json_object(dict(reversed(list(value.items())))))
        self.assertEqual(decode_json_object(result), value)
        self.assertTrue(result.isascii())
        self.assertIn(b'-0.0', result)

    def test_object_only_roots_and_no_container_coercion(self):
        for value in ([], (), None, 1, True, 'x', MappingProxyType({})):
            with self.subTest(type=type(value).__name__):
                self.assert_bad('object_required', encode_json_object, value)
        for payload in (b'[]', b'null', b'1', b'true', b'"x"'):
            self.assert_bad('object_required', decode_json_object, payload)

    def test_arbitrary_nested_objects_and_subclasses_never_invoke_hooks(self):
        class Evil:
            def __repr__(self): raise AssertionError('repr must not execute')
            def __iter__(self): raise AssertionError('iter must not execute')
        class List(list):
            def __iter__(self): raise AssertionError('subclass iterator must not execute')
        class Dict(dict):
            def __iter__(self): raise AssertionError('subclass iterator must not execute')
        class Str(str):
            def encode(self, *args): raise AssertionError('subclass encode must not execute')
        class Int(int):
            def __str__(self): raise AssertionError('subclass conversion must not execute')
        for value in (Evil(), List(), Dict(), Str('a'), Int(1), Decimal('1.0'), (1,), {1}, b'x'):
            self.assert_bad('invalid_json_type', encode_json_object, {'x': value})
        self.assert_bad('invalid_json_key', encode_json_object, {Str('a'): 1})

    def test_nonstring_keys_never_coerce_to_duplicate_text(self):
        for key in (1, True, None, 1.5, ('x',)):
            self.assert_bad('invalid_json_key', encode_json_object, {key: 1})
        self.assert_bad('invalid_json_key', encode_json_object, {1: 'numeric', '1': 'text'})

    def test_nonfinite_numbers_and_transport_float_overflow_fail(self):
        for value in (float('nan'), float('inf'), -float('inf')):
            self.assert_bad('non_finite_number', encode_json_object, {'n': value})
        for token in (b'NaN', b'Infinity', b'-Infinity', b'1e9999'):
            self.assert_bad('non_finite_number', decode_json_object, b'{"n":'+token+b'}')

    def test_integer_budget_does_not_depend_on_global_conversion_setting(self):
        limit = 10 ** INTEGER_MAX_DIGITS
        for value in (limit - 1, -(limit - 1)):
            self.assertEqual(decode_json_object(encode_json_object({'n': value})), {'n': value})
        for value in (limit, -limit, 1 << 100000):
            self.assert_bad('number_too_large', encode_json_object, {'n': value})
        self.assert_bad('number_too_large', decode_json_object, b'{"n":'+b'9'*641+b'}')
        old = sys.get_int_max_str_digits()
        try:
            sys.set_int_max_str_digits(640)
            self.assertEqual(decode_json_object(encode_json_object({'n': limit - 1})), {'n': limit - 1})
        finally:
            sys.set_int_max_str_digits(old)

    def test_scalar_unicode_controls_and_normalization_are_preserved(self):
        value = {'é': '\x1b]52;c;secret\x07\x00\x85\u202e\u2066\u2028\ufeff🧠e\u0301'}
        encoded = encode_json_object(value)
        self.assertEqual(decode_json_object(encoded), value)
        self.assertEqual(decode_json_object('{"é":"🧠"}'.encode()), {'é': '🧠'})
        self.assertEqual(decode_json_object(b'{"x":"\\ud83e\\udde0"}'), {'x': '🧠'})

    def test_surrogates_in_keys_values_and_utf8_transport_fail(self):
        for char in ('\ud800', '\udfff'):
            self.assert_bad('invalid_unicode', encode_json_object, {'x': char})
            self.assert_bad('invalid_unicode', encode_json_object, {char: 'x'})
        for payload in (b'{"x":"\\ud800"}', b'{"\\udfff":1}', b'{"x":"\xed\xa0\x80"}', b'\xff'):
            self.assert_bad('invalid_unicode', decode_json_object, payload)

    def test_duplicate_keys_fail_at_every_depth_and_after_unescaping(self):
        for payload in (b'{"x":1,"x":2}', b'{"x":{"k":1,"\\u006b":2}}',
                        b'{"x":[{"x":1,"x":2}]}', b'{"\\ud83e\\udde0":1,"'+ '🧠'.encode()+b'":2}'):
            self.assert_bad('duplicate_json_key', decode_json_object, payload)

    def test_cycles_fail_but_shared_children_are_copied(self):
        cyclic = {}; cyclic['x'] = cyclic
        self.assert_bad('cyclic_json', encode_json_object, cyclic)
        sequence = []; sequence.append(sequence)
        self.assert_bad('cyclic_json', encode_json_object, {'x': sequence})
        child = {'a': [1]}; data = {'x': child, 'y': child}
        copied = decode_json_object(encode_json_object(data))
        copied['x']['a'].append(2)
        self.assertEqual(copied['y']['a'], [1]); self.assertEqual(child, {'a': [1]})

    def test_depth_limit_is_exact_and_wire_is_checked_before_decoder(self):
        self.assertEqual(decode_json_object(encode_json_object(nested(32))), nested(32))
        self.assert_bad('json_too_deep', encode_json_object, nested(33))
        self.assert_bad('json_too_deep', decode_json_object, b'{"x":'*5000+b'{}'+b'}'*5000)
        value = {'x': '[{\\"}]]'*100}
        self.assertEqual(decode_json_object(encode_json_object(value), max_depth=1), value)

    def test_exact_canonical_size_and_wire_whitespace_are_bounded(self):
        # Eight bytes of object/string punctuation, the remainder is content.
        self.assertEqual(len(encode_json_object({'x': 'a'*(RESULT_MAX_BYTES-8)})), RESULT_MAX_BYTES)
        self.assert_bad('json_too_large', encode_json_object, {'x': 'a'*(RESULT_MAX_BYTES-7)})
        self.assertEqual(encode_json_object({'x': 'é'}, max_bytes=14), b'{"x":"\\u00e9"}')
        self.assert_bad('json_too_large', encode_json_object, {'x': 'é'}, max_bytes=13)
        self.assert_bad('json_too_large', decode_json_object, '{"x":"é"}'.encode(), max_bytes=13)
        self.assert_bad('json_too_large', decode_json_object, b' '*20+b'{}', max_bytes=10)

    def test_large_shared_dag_and_wide_containers_stop_at_budget(self):
        child = ['x'*100]
        self.assert_bad('json_too_large', encode_json_object, {'x': [child]*1000}, max_bytes=1024)
        self.assert_bad('json_too_large', encode_json_object, {'x': [0]*500}, max_bytes=100)

    def test_malformed_utf16_bom_trailing_and_unescaped_control_payloads(self):
        for payload in (b'', b'{}{}', b'{} log', b'{', b'{"x":1,}', b'{"x":"\x1b"}',
                        b'\xef\xbb\xbf{}', '{}'.encode('utf-16'), b'{"x":01}', b'{"x":True}'):
            with self.subTest(payload=repr(payload)):
                with self.assertRaises(ResultBoundaryError): decode_json_object(payload)
        self.assertEqual(decode_json_object(b' \n {} \t'), {})

    def test_key_sorting_is_preceded_by_a_cumulative_size_bound(self):
        # Individually bounded keys can still exceed the total budget. Reject
        # before sorting or inspecting arbitrary values under those keys.
        value = {'a'*80+'0': object(), 'a'*80+'1': object()}
        self.assert_bad('json_too_large', encode_json_object, value, max_bytes=128)
        self.assert_bad('json_too_large', encode_json_object, {'x'*1000: None}, max_bytes=128)

    def test_wrong_wire_types_and_invalid_host_limits(self):
        for payload in ('{}', bytearray(b'{}'), memoryview(b'{}'), None):
            self.assert_bad('invalid_wire_type', decode_json_object, payload)
        for option in ({'max_bytes': True}, {'max_bytes': 0}, {'max_bytes': RESULT_MAX_BYTES+1},
                       {'max_depth': True}, {'max_depth': 0}, {'max_depth': 37}):
            with self.assertRaises(ValueError): encode_json_object({}, **option)
            with self.assertRaises(ValueError): decode_json_object(b'{}', **option)


class ProviderOutcomeTests(unittest.TestCase):
    def test_every_status_and_registered_reason_obeys_local_scope_and_raw_preservation(self):
        for status, reasons in OUTCOME_REASONS.items():
            for reason in reasons:
                with self.subTest(status=status, reason=reason):
                    pair = None if status == 'not_applicable' else dict(PAIR)
                    plugin = IDENTITY if status in ('valid', 'invalid') else None
                    diagnostics = (Diagnostic('failure', 'fixture'),) if status in ('invalid', 'plugin_error') else ()
                    description = {'model': 'fixture'} if status == 'valid' else None
                    result = ModelResolution(model_override=pair, status=status, reason=reason,
                                             plugin=plugin, diagnostics=diagnostics, description=description)
                    self.assertEqual(result.model_override, pair)
                    self.assertEqual(result.validation_scope, 'local')
                    self.assertEqual(result.description, description)
                    self.assertEqual(result.to_dict()['model_resolution']['reason'], reason)
        with self.assertRaises(TypeError): OUTCOME_REASONS['bad'] = frozenset()

    def test_status_reason_types_and_cross_combinations_are_rejected(self):
        for status, reason in [('valid', 'invalid_model_spec'), ('unknown', None), ('invalid', None),
                              ([], None), ('plugin_error', []), ('unchecked', 'provider_missing')]:
            with self.assertRaises(ResultBoundaryError):
                ModelResolution(model_override=PAIR, status=status, reason=reason, plugin=IDENTITY)

    def test_missing_requests_and_identity_claims_are_consistent(self):
        for args in ({'model_override': None, 'status': 'valid', 'plugin': IDENTITY, 'description': {}},
                     {'model_override': PAIR, 'status': 'not_applicable', 'reason': 'no_override'},
                     {'model_override': PAIR, 'status': 'unchecked', 'reason': 'not_requested', 'plugin': IDENTITY},
                     {'model_override': PAIR, 'status': 'valid', 'description': {}},
                     {'model_override': PAIR, 'status': 'invalid', 'reason': 'invalid_model_spec'}):
            with self.assertRaises(ResultBoundaryError): ModelResolution(**args)

    def test_failed_outcome_never_accepts_description_or_warning_only_diagnostics(self):
        for description in ({}, {'model': 'fiction'}, []):
            with self.assertRaises(ResultBoundaryError):
                ModelResolution(model_override=PAIR, status='invalid', reason='invalid_model_spec',
                    plugin=IDENTITY, diagnostics=(Diagnostic('failure', 'bad'),), description=description)
        for diagnostics in ((), (Diagnostic('note', 'note', 'warning'),)):
            with self.assertRaises(ResultBoundaryError):
                ModelResolution(model_override=PAIR, status='plugin_error', reason='plugin_exception', diagnostics=diagnostics)

    def test_success_retains_info_and_warning_but_never_error_diagnostics(self):
        diagnostics = (Diagnostic('hint', 'detail', 'info'), Diagnostic('warning.test', 'careful', 'warning', 0, 1))
        result = accepted(diagnostics=diagnostics)
        self.assertEqual(result.status, 'valid'); self.assertEqual(result.diagnostics, diagnostics)
        broken = accepted(diagnostics=(Diagnostic('failure', 'no'),))
        self.assertEqual((broken.status, broken.reason), ('plugin_error', 'invalid_plugin_result'))
        self.assertIsNone(broken.description); self.assertEqual(broken.model_override, PAIR)

    def test_bad_requests_are_host_errors_not_model_rejections(self):
        for pair in (None, {}, {'provider': 'example'}, {'provider': 'Example', 'spec': 'x'},
                     {'provider': 'example', 'spec': ''}, {'provider': 'example', 'spec': '\ud800'},
                     {'provider': 'example', 'spec': 'x'*16385}, {'provider': 'example', 'spec': 'x', 'extra': 1}):
            with self.assertRaises(ResultBoundaryError): result_from_plugin(pair, IDENTITY, ModelSpecResult({}))

    def test_api_identity_and_independent_version_schema_fields_are_enforced(self):
        for identity in (None, {'provider': 'example'}, PluginIdentity(True, 'example', 'x', 'y'),
                         PluginIdentity(2, 'example', 'x', 'y'), PluginIdentity(1, 'other', 'x', 'y'),
                         PluginIdentity(1, 'example', '', 'y'), PluginIdentity(1, 'example', 'x', '\x1b'),
                         PluginIdentity(1, 'example', 'x'*129, 'y'), PluginIdentity(1, 'example', 'x', 'y'*257)):
            with self.assertRaises(ResultBoundaryError): result_from_plugin(PAIR, identity, ModelSpecResult({}))
        result = accepted()
        self.assertEqual(result.plugin, IDENTITY)
        self.assertEqual(result.description_schema, 'example.model.v3')

    def test_result_and_raw_reports_are_detached_at_every_level(self):
        pair = dict(PAIR); child = [1]; description = {'x': child, 'y': child}
        diagnostic = Diagnostic('hint', 'original', 'info')
        result = result_from_plugin(pair, IDENTITY, ModelSpecResult(description, (diagnostic,)))
        pair['spec'] = 'changed'; child.append(2); description['new'] = True
        object.__setattr__(diagnostic, 'message', 'changed')
        report = result.to_dict(); report['model_override']['spec'] = 'other'
        report['model_resolution']['description']['x'].append(3)
        report['model_resolution']['diagnostics'][0]['message'] = 'other'
        report['model_resolution']['plugin']['version'] = 'other'
        self.assertEqual(result.model_override, PAIR)
        self.assertEqual(result.description, {'x': [1], 'y': [1]})
        self.assertEqual(result.diagnostics[0].message, 'original')
        self.assertEqual(result.plugin, IDENTITY)
        with self.assertRaises(FrozenInstanceError): result.status = 'invalid'

    def test_malformed_result_types_and_missing_record_fields_are_plugin_errors(self):
        class Impostor:
            @property
            def description(self): raise AssertionError('property must not execute')
        for value in ({'description': {}}, '{}', None, Impostor(), object.__new__(ModelSpecResult)):
            result = result_from_plugin(PAIR, IDENTITY, value)
            self.assertEqual((result.status, result.reason), ('plugin_error', 'invalid_plugin_result'))
            self.assertEqual(result.model_override, PAIR); self.assertIsNone(result.description)

    def test_malformed_description_corpus_is_not_misclassified_as_invalid_spec(self):
        cyclic = {}; cyclic['x'] = cyclic
        for value in (None, [], {'x': float('nan')}, {'x': object()}, cyclic, nested(33),
                      {'x': '\ud800'}, {'x': 'x'*RESULT_MAX_BYTES}):
            result = result_from_plugin(PAIR, IDENTITY, ModelSpecResult(value))
            self.assertEqual(result.status, 'plugin_error'); self.assertIsNone(result.description)
            self.assertEqual(result.model_override, PAIR)

    def test_complete_result_budget_includes_raw_identity_and_all_diagnostics(self):
        # The description alone fits; its envelope does not. Nothing is truncated.
        result = accepted({'x': 'a'*(RESULT_MAX_BYTES-8)})
        self.assertEqual(result.reason, 'invalid_plugin_result')
        self.assertEqual(result.diagnostics[0].code, 'json_too_large')
        result = accepted(diagnostics=tuple(Diagnostic('note', 'x'*16384, 'info') for _ in range(100)))
        self.assertEqual(result.reason, 'invalid_plugin_result')
        self.assertEqual(result.diagnostics[0].code, 'json_too_large')
        self.assertEqual(accepted({'x': 'a'*(RESULT_MAX_BYTES-4096)}).status, 'valid')

    def test_expected_spec_and_config_errors_have_distinct_outcomes(self):
        diagnostics = (Diagnostic('syntax', 'bad token', start=1, end=2),)
        result = result_from_exception(PAIR, IDENTITY, InvalidModelSpecError('rejected', diagnostics=diagnostics))
        self.assertEqual((result.status, result.reason), ('invalid', 'invalid_model_spec'))
        self.assertEqual(result.diagnostics[1], diagnostics[0]); self.assertIsNone(result.description)
        result = result_from_exception(PAIR, IDENTITY, InvalidProviderConfigError('config'))
        self.assertEqual((result.status, result.reason), ('plugin_error', 'invalid_provider_config'))
        self.assertEqual(result.model_override, PAIR)

    def test_malformed_expected_exception_diagnostics_are_result_errors(self):
        missing = InvalidModelSpecError('x'); del missing.diagnostics
        for error in (InvalidModelSpecError(object()), missing,
                      InvalidProviderConfigError('bad', diagnostics=(Diagnostic('config', 'bad', start=0, end=1),)),
                      InvalidModelSpecError('bad', diagnostics=(object.__new__(Diagnostic),))):
            result = result_from_exception(PAIR, IDENTITY, error)
            self.assertEqual(result.reason, 'invalid_plugin_result')
            self.assertEqual(result.model_override, PAIR)

    def test_unexpected_exceptions_do_not_execute_str_or_echo_secrets(self):
        class Unexpected(Exception):
            def __str__(self): raise AssertionError('must not stringify an unexpected exception')
        for error in (RuntimeError('secret\x1b[2J'), Unexpected()):
            result = result_from_exception(PAIR, IDENTITY, error)
            self.assertEqual(result.reason, 'plugin_exception')
            self.assertNotIn('secret', render_resolution(result))
        for error in (SystemExit(7), KeyboardInterrupt(), GeneratorExit()):
            with self.assertRaises(TypeError): result_from_exception(PAIR, IDENTITY, error)

    def test_diagnostic_offsets_use_codepoints_not_bytes_and_allow_empty_spans(self):
        raw = '🧠é\r\n'
        for start, end in ((0, 0), (0, 1), (1, 4), (4, 4)):
            d = Diagnostic('position', 'text', 'info', start, end)
            self.assertEqual(validate_diagnostics((d,), raw_spec=raw), (d,))
        for start, end in ((True, 1), (0, False), (0.0, 1), (-1, 0), (3, 2), (0, 5), (None, 1), (1, None)):
            with self.assertRaises(ResultBoundaryError):
                validate_diagnostics((Diagnostic('x', 'x', 'info', start, end),), raw_spec=raw)

    def test_diagnostic_types_codes_severity_message_and_count_are_checked(self):
        cases = ((Diagnostic('UPPER', 'x'),), (Diagnostic('x\x1b', 'x'),), (Diagnostic('x'*129, 'x'),),
                 (Diagnostic('x', ''),), (Diagnostic('x', '\ud800'),), (Diagnostic('x', 'x', 'fatal'),),
                 (Diagnostic('x', 'x', True),), (Diagnostic('x', 'x'*16385),), [Diagnostic('x', 'x')],
                 (object(),), tuple(Diagnostic('x', 'x') for _ in range(257)))
        for value in cases:
            with self.assertRaises(ResultBoundaryError): validate_diagnostics(value, raw_spec=PAIR['spec'])
        self.assertEqual(len(validate_diagnostics(tuple(Diagnostic('x', 'x') for _ in range(DIAGNOSTIC_MAX_COUNT)),
                                                raw_spec='x')), DIAGNOSTIC_MAX_COUNT)
        message = 'é'*(DIAGNOSTIC_MAX_UTF8_BYTES//2)
        self.assertEqual(validate_diagnostics((Diagnostic('ok', message),), raw_spec='x')[0].message, message)

    def test_control_text_remains_exact_data_but_display_is_ascii_and_reversible(self):
        text = '\x1b]52;c;c2VjcmV0\x07\r\n\x85\u202e\u2066\u2028🧠'
        result = accepted({'unsafe': text}, (Diagnostic('note', text, 'warning'),))
        display = render_resolution(result)
        self.assertTrue(all(32 <= ord(c) <= 126 for c in display))
        self.assertEqual(json.loads(display), result.to_dict())
        self.assertEqual(result.diagnostics[0].message, text)
        self.assertNotIn(text, repr(result))

    def test_modules_import_without_discovery_network_or_tracker_construction(self):
        code = '''
import sys
import queuetie
def forbidden(*args, **kwargs):
 raise AssertionError('must not construct a tracker')
queuetie.Tracker.__init__ = forbidden
class Guard:
 def find_spec(self, fullname, path=None, target=None):
  if fullname.startswith(('queuetie.provider_plugins', 'importlib.metadata', 'socket')):
   raise AssertionError(fullname)
sys.meta_path.insert(0, Guard())
from queuetie import provider_json, provider_results, provider_transport
assert 'queuetie.provider_plugins' not in sys.modules
'''
        result = subprocess.run([sys.executable, '-B', '-c', code], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        root = Path(__file__).resolve().parents[1]
        for name in ('provider_json.py', 'provider_results.py', 'provider_transport.py'):
            ast.parse((root/'src/queuetie'/name).read_text(), feature_version=(3, 11))
