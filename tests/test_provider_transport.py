"""Malformed result-reply corpus: no worker launch or real provider dependency."""
from __future__ import annotations

import copy
import json
import unittest

from queuetie.provider_api import Diagnostic, ModelSpecResult, InvalidModelSpecError, InvalidProviderConfigError
from queuetie.provider_contract import PluginIdentity
from queuetie.provider_json import ResultBoundaryError, RESULT_MAX_BYTES
from queuetie.provider_results import (ModelResolution, result_from_plugin, result_from_exception,
                                      render_resolution)
from queuetie.provider_transport import (WORKER_PROTOCOL_VERSION, encode_worker_reply,
    decode_worker_reply, accept_worker_reply)

PAIR = {'provider': 'example', 'spec': '\ufeff🧠  raw\r\n\x1b\u202e'}
IDENTITY = PluginIdentity(1, 'example', '3.1+fixture', 'example.model.v4')
TOKEN = 'req:14.02'


def result():
    return result_from_plugin(PAIR, IDENTITY, ModelSpecResult({'model': 'fixture', 'raw': PAIR['spec']},
        (Diagnostic('hint', 'message\x1b\u202e', 'warning', 0, 1),)))


def wire(value):
    return json.dumps(value, ensure_ascii=True, separators=(',', ':')).encode('ascii')


def document():
    return json.loads(encode_worker_reply(result(), request_id=TOKEN))


class ProviderReplyTests(unittest.TestCase):
    def reject(self, payload, *, expected_plugin=None):
        with self.assertRaises(ResultBoundaryError):
            decode_worker_reply(payload, request_id=TOKEN, model_override=PAIR, expected_plugin=expected_plugin)
        failed = accept_worker_reply(payload, request_id=TOKEN, model_override=PAIR, expected_plugin=expected_plugin)
        self.assertEqual((failed.status, failed.reason), ('plugin_error', 'worker_protocol_error'))
        self.assertEqual(failed.model_override, PAIR)
        self.assertIsNone(failed.description)
        self.assertEqual(failed.plugin, expected_plugin)
        self.assertTrue(all(32 <= ord(c) <= 126 for c in render_resolution(failed)))
        return failed

    def test_success_roundtrip_binds_versions_and_preserves_codepoint_spans(self):
        original = result(); payload = encode_worker_reply(original, request_id=TOKEN)
        loaded = decode_worker_reply(payload, request_id=TOKEN, model_override=PAIR, expected_plugin=IDENTITY)
        self.assertEqual(original, loaded)
        self.assertEqual(loaded.to_dict(), original.to_dict())
        self.assertEqual(loaded.diagnostics[0].end, 1)
        self.assertEqual(WORKER_PROTOCOL_VERSION, 1)
        self.assertTrue(payload.isascii()); self.assertNotIn(b'\x1b', payload)
        loaded.description['model'] = 'changed'
        self.assertEqual(original.description['model'], 'fixture')

    def test_expected_rejections_and_plugin_errors_round_trip(self):
        values = [result_from_exception(PAIR, IDENTITY, InvalidModelSpecError('bad')),
                  result_from_exception(PAIR, IDENTITY, InvalidProviderConfigError('config')),
                  result_from_exception(PAIR, IDENTITY, RuntimeError('not exposed')),
                  ModelResolution(model_override=PAIR, status='plugin_error', reason='import_failed',
                                  diagnostics=(Diagnostic('import_failed', 'module failed'),))]
        for value in values:
            self.assertEqual(decode_worker_reply(encode_worker_reply(value, request_id=TOKEN),
                             request_id=TOKEN, model_override=PAIR), value)

    def test_host_only_statuses_cannot_come_from_worker(self):
        for status, reason, pair in (('not_applicable', 'no_override', None),
                                    ('unchecked', 'validation_skipped', PAIR),
                                    ('unvalidated', 'provider_missing', PAIR)):
            host = ModelResolution(model_override=pair, status=status, reason=reason)
            with self.assertRaises(ResultBoundaryError): encode_worker_reply(host, request_id=TOKEN)
            doc = document(); doc['data'] = host.to_dict(); self.reject(wire(doc))

    def test_wrong_versions_kind_correlation_and_types_are_rejected(self):
        for key, values in [('protocol_version', [True, 1.0, '1', 2, None]),
                            ('kind', ['log', None, []]), ('request_id', ['other', 1, None, []])]:
            for value in values:
                doc = document(); doc[key] = value; self.reject(wire(doc))

    def test_exact_schema_keys_at_every_envelope_layer(self):
        for path in ((), ('data',), ('data', 'model_resolution'), ('data', 'model_resolution', 'plugin')):
            for operation in ('remove', 'add'):
                doc = document(); node = doc
                for key in path: node = node[key]
                if operation == 'remove': del node[next(iter(node))]
                else: node['unexpected'] = True
                self.reject(wire(doc))

    def test_missing_changed_and_partial_raw_request_never_replace_captured_input(self):
        for pair in (None, {}, {'provider': 'other', 'spec': PAIR['spec']},
                     {'provider': 'example', 'spec': PAIR['spec'].replace('  ', ' ', 1)},
                     {'provider': 'example', 'spec': PAIR['spec'].replace('\r\n', '\n')},
                     {'provider': 'example', 'spec': PAIR['spec'], 'extra': True}):
            doc = document(); doc['data']['model_override'] = pair; self.reject(wire(doc))

    def test_bound_full_plugin_identity_cannot_change_schema_or_version(self):
        for identity in (PluginIdentity(1, 'example', 'other', IDENTITY.description_schema),
                         PluginIdentity(1, 'example', IDENTITY.plugin_version, 'other.schema')):
            self.reject(encode_worker_reply(result(), request_id=TOKEN), expected_plugin=identity)
        doc = document(); doc['data']['model_resolution']['plugin']['provider'] = 'other'
        self.reject(wire(doc))

    def test_absent_identity_null_schema_and_nonlocal_scope_cannot_fake_success(self):
        for key, value in (('plugin', None), ('description_schema', None), ('validation_scope', 'remote'),
                           ('validation_scope', None), ('description', None), ('description', [])):
            doc = document(); doc['data']['model_resolution'][key] = value; self.reject(wire(doc))
        doc = document(); node = doc['data']['model_resolution']
        node.update(status='plugin_error', reason='import_failed', plugin=None, description=None,
                    diagnostics=[{'code': 'error', 'message': 'error', 'severity': 'error'}])
        self.reject(wire(doc))  # Schema without any plugin identity.

    def test_diagnostic_transport_keys_null_offsets_and_wrong_types(self):
        base = {'code': 'note', 'message': 'note', 'severity': 'warning'}
        cases = [None, {}, [None], [base, 1], [dict(base, start=0)], [dict(base, start=None, end=None)],
                 [dict(base, start=False, end=1)], [dict(base, start=0, end=1.0)],
                 [dict(base, start=0, end=100)], [dict(base, extra=1)], [base]*257]
        for value in cases:
            doc = document(); doc['data']['model_resolution']['diagnostics'] = value; self.reject(wire(doc))

    def test_wire_status_reason_consistency_and_severity(self):
        for status, reason in [('valid', 'provider_missing'), ('valid', []), ([], None),
                               ('invalid', 'plugin_exception'), ('plugin_error', 'invalid_model_spec')]:
            doc = document(); node = doc['data']['model_resolution']; node.update(status=status, reason=reason)
            self.reject(wire(doc))
        doc = document(); doc['data']['model_resolution']['diagnostics'][0]['severity'] = 'error'
        self.reject(wire(doc))

    def test_duplicate_keys_at_nested_and_top_levels_are_not_last_wins(self):
        raw = encode_worker_reply(result(), request_id=TOKEN)
        cases = [raw.replace(b'"protocol_version":1', b'"protocol_version":2,"protocol_version":1'),
                 raw.replace(b'"status":"valid"', b'"status":"invalid","status":"valid"'),
                 raw.replace(b'"model":"fixture"', b'"model":0,"\\u006dodel":"fixture"'),
                 raw.replace(b'"code":"hint"', b'"code":"error","code":"hint"')]
        for payload in cases:
            failed = self.reject(payload)
            self.assertEqual(failed.diagnostics[0].code, 'duplicate_json_key')

    def test_binary_nonfinite_unicode_cycle_equivalents_and_control_injection_fail(self):
        raw = encode_worker_reply(result(), request_id=TOKEN)
        for payload in (raw+b'\nlog\x1b[2J', b'\xff', b'\xef\xbb\xbf'+raw,
                        raw.replace(b'"model":"fixture"', b'"model":NaN'),
                        raw.replace(b'"model":"fixture"', b'"model":1e999'),
                        raw.replace(b'"model":"fixture"', b'"model":"\\ud800"'),
                        raw.replace(b'"model":"fixture"', b'"model":"\x1b[2J"')):
            self.reject(payload)

    def test_wire_byte_limit_and_canonical_expansion_limit_are_enforced(self):
        self.reject(b' '*(RESULT_MAX_BYTES+1))
        doc = document(); doc['data']['model_resolution']['description'] = {'x': 'é'*(RESULT_MAX_BYTES//4)}
        payload = json.dumps(doc, ensure_ascii=False).encode('utf-8')
        self.assertLess(len(payload), RESULT_MAX_BYTES)
        self.reject(payload)

    def test_description_depth_is_checked_separately_from_envelope_depth(self):
        doc = document(); node = {}
        for _ in range(32): node = {'x': node}
        doc['data']['model_resolution']['description'] = node
        self.reject(wire(doc))
        node = {}
        for _ in range(31): node = {'x': node}
        value = result_from_plugin(PAIR, IDENTITY, ModelSpecResult(node))
        self.assertEqual(decode_worker_reply(encode_worker_reply(value, request_id=TOKEN),
                         request_id=TOKEN, model_override=PAIR), value)
        self.reject(b'{"x":'*10000+b'{}'+b'}'*10000)

    def test_maximum_supported_request_token_and_near_limit_result(self):
        token = 'x'*128
        value = result_from_plugin(PAIR, IDENTITY, ModelSpecResult({'x': 'a'*(RESULT_MAX_BYTES-4096)}))
        self.assertEqual(value.status, 'valid')
        payload = encode_worker_reply(value, request_id=token)
        self.assertLessEqual(len(payload), RESULT_MAX_BYTES)
        self.assertEqual(decode_worker_reply(payload, request_id=token, model_override=PAIR), value)

    def test_host_input_errors_are_not_relabelled_as_worker_failures(self):
        for token in ('', 'x'*129, '\x1b', [], None):
            with self.assertRaises(ValueError): accept_worker_reply(b'{}', request_id=token, model_override=PAIR)
        for pair in (None, {}, {'provider': 'wrong provider', 'spec': 'x'}):
            with self.assertRaises(ValueError): accept_worker_reply(b'{}', request_id=TOKEN, model_override=pair)
        with self.assertRaises(ValueError):
            accept_worker_reply(b'{}', request_id=TOKEN, model_override=PAIR,
                                expected_plugin=PluginIdentity(1, 'other', 'x', 'x'))

    def test_wrong_binary_message_type_is_a_typed_protocol_failure(self):
        for payload in ('{}', None, {}, bytearray(b'{}')):
            self.reject(payload)

    def test_malformed_message_corpus_never_leaks_untyped_exceptions(self):
        # Deterministic replacement corpus at every data node, including scalars
        # where maps/lists/statuses are expected. This is not a fuzzing claim.
        values = [None, False, True, 0, 1.0, '', 'bad\x1b', [], {}, [None]]
        paths = [(), ('data',), ('data', 'model_override'), ('data', 'model_resolution')]
        paths += [('data', 'model_resolution', key) for key in document()['data']['model_resolution']]
        for path in paths:
            for replacement in values:
                doc = document()
                if not path: doc = replacement
                else:
                    node = doc
                    for key in path[:-1]: node = node[key]
                    if type(node[path[-1]]) is type(replacement) and node[path[-1]] == replacement:
                        continue
                    node[path[-1]] = copy.deepcopy(replacement)
                # {} is a valid successful description; [] is valid diagnostics.
                valid = path == ('data', 'model_resolution', 'description') and replacement == {} and type(replacement) is dict
                valid |= path == ('data', 'model_resolution', 'diagnostics') and replacement == [] and type(replacement) is list
                if valid: continue
                with self.subTest(path=path, replacement=repr(replacement)):
                    self.reject(wire(doc))
