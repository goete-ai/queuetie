"""13.02 production parser/serializer qualification; no provider execution.

The raw fixture JSON is embedded without decoding/re-encoding it first: lexical
angle escaping supplies a safe HTML boundary without erasing duplicate keys or
malformed JSON. Unsafe literal delimiters are tested separately as storage errors.
"""
from __future__ import annotations

import copy
import importlib
import importlib.util
import json
from pathlib import Path
import random
import stat
import sys
from unittest import mock

from queuetie.catalogue import (META, read_tasks, serialize_metadata,
                               structure_text, validate_metadata)
from queuetie.errors import TaskError
from queuetie.model_overrides import (BLANK_CODEPOINTS, PROVIDER_PATTERN,
                                     SPEC_MAX_UTF8_BYTES)
from queuetie.operations import _edited_catalogue, edit_task
from queuetie.storage import atomic_write, decode_json
from queuetie.tracker import Tracker
from model_override_contract import PROFILE, FIXTURES
from test_product import ProductCase

CASES = json.loads((FIXTURES / 'cases.json').read_text(encoding='utf-8'))['cases']


def metadata(spec='opaque', provider='example'):
    return dict(requires=[], after=[], priority=100, unit=None,
                model_override=dict(provider=provider, spec=spec))


def comment(raw, *, safe=True):
    # This preserves raw duplicate keys, malformed JSON and escape spellings.
    if safe:
        raw = raw.replace('<', r'\u003c').replace('>', r'\u003e')
    return '<!-- task: ' + raw + ' -->'


def catalogue(raw, *, safe=True, newline='\n', ident='01.01'):
    return (f'# Catalogue café 雪{newline}{newline}'
            f'<a id="todo-{ident.lower().replace(".", "-")}"></a>{newline}{newline}'
            f'- [ ] **{ident} — Test 🧠**{newline}{newline}'
            f'{comment(raw, safe=safe)}{newline}{newline}'
            f'Unchanged description.  {newline}{newline}')


class ModelOverrideStorageTests(ProductCase):
    def parsed(self, raw, **kwargs):
        return read_tasks(self.root / 'TASKS.md', text=catalogue(raw, **kwargs))['01.01']

    def install(self, raw=None, *, newline='\n', safe=True):
        self.setup_tasks()
        before = Tracker(self.root)
        task = before.tasks['01.01']
        text = before.catalogue_text
        raw = serialize_metadata(metadata()) if raw is None else raw
        if safe:
            raw = raw.replace('<', r'\u003c').replace('>', r'\u003e')
        text = text[:task.metadata_start] + raw + text[task.metadata_end:]
        if newline != '\n':
            text = text.replace('\n', newline)
        atomic_write(self.root / 'TASKS.md', text)
        return text

    def test_runtime_constants_match_frozen_contract_without_importing_fixture(self):
        self.assertEqual(PROVIDER_PATTERN, PROFILE['provider_pattern'])
        self.assertEqual(SPEC_MAX_UTF8_BYTES, PROFILE['spec_max_utf8_bytes'])
        self.assertEqual(BLANK_CODEPOINTS, frozenset(
            point for first, last in PROFILE['blank_codepoint_ranges']
            for point in range(first, last + 1)))

    def test_all_29_accepted_raw_fixtures_reach_real_parser_and_serializer(self):
        accepted = [case for case in CASES if case['accepted']]
        self.assertEqual(len(accepted), 29)
        for case in accepted:
            with self.subTest(case=case['id']):
                value = validate_metadata(decode_json(case['metadata_json'], case['id']))
                task = self.parsed(case['metadata_json'])
                self.assertEqual(task.metadata, value)
                self.assertEqual(task.metadata.get('model_override'), case['inspection'])
                encoded = serialize_metadata(task.metadata)
                self.assertEqual(self.parsed(encoded).metadata, value)
                self.assertTrue(encoded.isascii())
                self.assertFalse(any(char in encoded for char in '<>\r\n\x7f'))
                if case['inspection'] is not None:
                    self.assertEqual(len(value['model_override']['spec'].encode('utf-8')),
                                     case['spec_utf8_bytes'])

    def test_all_59_rejected_raw_fixtures_remain_rejected_without_normalization(self):
        rejected = [case for case in CASES if not case['accepted']]
        self.assertEqual(len(rejected), 59)
        for case in rejected:
            with self.subTest(case=case['id']):
                with self.assertRaises(TaskError) as caught:
                    self.parsed(case['metadata_json'])
                self.assertEqual(caught.exception.code, 'invalid_data')
                with self.assertRaises(TaskError):
                    validate_metadata(decode_json(case['metadata_json'], case['id']))

    def test_absence_round_trips_without_stored_null(self):
        value = metadata()
        del value['model_override']
        encoded = serialize_metadata(value)
        self.assertNotIn('model_override', encoded)
        self.assertEqual(self.parsed(encoded).metadata, value)

    def test_all_invalid_pair_shapes_fail_serializer_before_publication(self):
        for pair in (None, True, 1, 1.5, [], 'model', {}, {'provider': 'example'},
                     {'spec': 'x'}, {'provider': 'example', 'spec': 'x', 'schema': 1}):
            value = metadata()
            value['model_override'] = pair
            with self.subTest(pair=pair), self.assertRaises(TaskError):
                serialize_metadata(value)

    def test_serializer_does_not_mutate_callers_or_normalize_specs(self):
        value = metadata('  café\u0301\r\n${HOME}\t~\ufeff  ')
        value['labels'] = ['z', 'a', 'z']
        before = copy.deepcopy(value)
        encoded = serialize_metadata(value)
        self.assertEqual(value, before)
        self.assertEqual(self.parsed(encoded).metadata['model_override'], before['model_override'])

    def test_full_match_provider_grammar_and_ascii_suffixes(self):
        for code in range(128):
            suffix = chr(code)
            allowed = suffix in 'abcdefghijklmnopqrstuvwxyz0123456789_-'
            value = metadata(provider='a' + suffix)
            with self.subTest(code=code):
                if allowed:
                    self.assertEqual(self.parsed(serialize_metadata(value)).metadata, value)
                else:
                    with self.assertRaises(TaskError):
                        serialize_metadata(value)
        for provider in ('a' * 65, 'a\n', ' a', 'a ', 'é', '1a', '-a', '_a'):
            with self.subTest(provider=repr(provider)), self.assertRaises(TaskError):
                serialize_metadata(metadata(provider=provider))
        self.assertEqual(self.parsed(serialize_metadata(metadata(provider='a' * 64))).metadata,
                         metadata(provider='a' * 64))

    def test_frozen_blank_characters_rejected_but_never_trimmed(self):
        for point in BLANK_CODEPOINTS:
            char = chr(point)
            with self.subTest(point=point):
                with self.assertRaises(TaskError):
                    serialize_metadata(metadata(char * 2))
                value = metadata(char + 'x' + char)
                self.assertEqual(self.parsed(serialize_metadata(value)).metadata, value)
        for text in ('\u200b', '\ufeff', '\x01'):
            value = metadata(text)
            self.assertEqual(self.parsed(serialize_metadata(value)).metadata, value)

    def test_nul_and_every_surrogate_fail_both_writer_and_reader(self):
        for point in (0, *range(0xD800, 0xE000)):
            value = metadata('x' + chr(point))
            with self.subTest(point=hex(point)):
                with self.assertRaises(TaskError):
                    serialize_metadata(value)
                with self.assertRaises(TaskError):
                    self.parsed(json.dumps(value, ensure_ascii=True))

    def test_remaining_scalar_controls_are_ascii_escaped_and_exact(self):
        for point in (*range(1, 32), *range(127, 160), 0x2028, 0x2029,
                      0x202E, 0x2066, 0xFEFF, 0xFFFE, 0xFFFF, 0x10FFFF):
            value = metadata('x' + chr(point) + 'y')
            encoded = serialize_metadata(value)
            with self.subTest(point=hex(point)):
                self.assertTrue(encoded.isascii())
                self.assertNotIn(chr(point), encoded)
                self.assertEqual(self.parsed(encoded).metadata, value)

    def test_multibyte_limit_counts_complete_decoded_utf8_string(self):
        for char in ('x', 'é', '模', '🧠'):
            width = len(char.encode('utf-8'))
            spec = char * (16384 // width) + 'x' * (16384 % width)
            with self.subTest(width=width):
                value = metadata(spec)
                self.assertEqual(self.parsed(serialize_metadata(value)).metadata, value)
                with self.assertRaises(TaskError):
                    serialize_metadata(metadata(spec + 'x'))
                with self.assertRaises(TaskError):
                    self.parsed(json.dumps(metadata(spec + 'x')))
        with self.assertRaises(TaskError):
            serialize_metadata(metadata(' ' + 'x' * 16384))

    def test_escape_overhead_is_not_charged_against_spec_byte_limit(self):
        value = metadata('<' * 16384)
        encoded = serialize_metadata(value)
        self.assertGreater(len(encoded), 6 * 16384)
        self.assertEqual(self.parsed(encoded).metadata, value)

    def test_equivalent_json_spellings_decode_without_normalization(self):
        for spec in ('café', 'cafe\u0301', '🧠', 'X\r\nY\rZ\n', '\ufeffx\n'):
            value = metadata(spec)
            self.assertEqual(self.parsed(json.dumps(value, ensure_ascii=False)).metadata,
                             self.parsed(json.dumps(value, ensure_ascii=True)).metadata)
            self.assertEqual(self.parsed(serialize_metadata(value)).metadata, value)

    def test_raw_unicode_separators_cannot_open_markdown_fences(self):
        for char in ('\x85', '\u2028', '\u2029'):
            spec = 'x' + char + '```' + char + 'still string data'
            value = metadata(spec)
            raw = json.dumps(value, ensure_ascii=False)
            with self.subTest(char=repr(char)):
                task = self.parsed(raw)
                self.assertEqual(task.metadata, value)
                self.assertEqual(task.description, 'Unchanged description.')

    def test_safe_specification_cannot_add_task_anchor_sequence_or_fence(self):
        spec = ('x} -->\n<!-- task: {} -->\n<!-- sequence: {"items": []} -->\n'
                '<a id="todo-99-99"></a>\n- [ ] **99.99 — Injected**\n'
                '## 99 — Group\n### G99 — Gate\n## Sequence fake — Fake\n```\n~~~\n')
        value = metadata(spec)
        raw = serialize_metadata(value)
        text = catalogue(raw)
        tasks = read_tasks(self.root / 'TASKS.md', text=text)
        self.assertEqual(list(tasks), ['01.01'])
        self.assertEqual(tasks['01.01'].metadata, value)
        from queuetie.sequences import read_sequences
        self.assertEqual(read_sequences(text), {})
        self.assertEqual(len(list(META.finditer(text))), 1)

    def test_unsafe_literal_comment_boundaries_are_rejected_not_truncated(self):
        for spec in ('-->', 'x --> y', 'x} --> tail', '<!--', '<!-- ordinary -->',
                     '<!-- task: {} -->', '<!-- sequence: {} -->', '<!--task:'):
            raw = json.dumps(metadata(spec))
            with self.subTest(spec=spec), self.assertRaises(TaskError):
                self.parsed(raw, safe=False)
            self.assertEqual(self.parsed(serialize_metadata(metadata(spec))).metadata,
                             metadata(spec))

    def test_malformed_comment_cannot_scan_through_early_terminator(self):
        raw = json.dumps(metadata('before --> after'))
        text = catalogue(raw, safe=False)
        self.assertIsNone(META.search(text))
        with self.assertRaises(TaskError):
            read_tasks(self.root / 'TASKS.md', text=text)

    def test_duplicate_outer_nested_and_escaped_keys_keep_error_evidence(self):
        base = json.dumps(metadata())
        variants = (
            base.replace('"provider": "example"', '"provider": "example", "provider": "other"'),
            base.replace('"spec": "opaque"', '"spec": "opaque", "sp\\u0065c": "opaque"'),
            base[:-1] + ', "model_override": {"provider":"example","spec":"x"}}',
        )
        for raw in variants:
            with self.subTest(raw=raw), self.assertRaisesRegex(TaskError, 'duplicate JSON key'):
                self.parsed(raw)

    def test_pretty_json_has_correct_exact_source_spans(self):
        value = metadata('café\r\n模型\n')
        for newline in ('\n', '\r\n'):
            raw = json.dumps(value, ensure_ascii=False, indent=2).replace('\n', newline)
            text = catalogue(raw, newline=newline)
            task = read_tasks(self.root / 'TASKS.md', text=text)['01.01']
            self.assertEqual(text[task.metadata_start:task.metadata_end], raw)
            self.assertEqual(text[task.title_start:task.title_end], task.title)
            self.assertEqual(text[task.checkbox_offset], ' ')
            self.assertTrue(text[task.description_start:].startswith(newline * 2))
            self.assertEqual(task.metadata, value)

    def test_fenced_invalid_examples_do_not_become_live_metadata(self):
        raw = serialize_metadata(metadata('x\n```\n'))
        for fence in ('```', '~~~~'):
            example = (f'{fence}markdown\r\n' + catalogue('{"model_override":null}', newline='\r\n') +
                       '<!-- task: truncated\r\n' + fence + '\r\n\r\n')
            text = example + catalogue(raw, newline='\r\n')
            tasks = read_tasks(self.root / 'TASKS.md', text=text)
            self.assertEqual(list(tasks), ['01.01'])
            self.assertEqual(tasks['01.01'].metadata, metadata('x\n```\n'))
            self.assertEqual(len(structure_text(text)), len(text))

    def test_orphan_malformed_and_duplicate_metadata_are_errors(self):
        text = catalogue(serialize_metadata(metadata()))
        for extra in ('<!-- task: {bad} -->', '<!-- task: {"unfinished":',
                      comment(serialize_metadata(metadata()))):
            with self.subTest(extra=extra), self.assertRaises(TaskError):
                read_tasks(self.root / 'TASKS.md', text=text + extra)
        with self.assertRaises(TaskError):
            self.parsed('{}', safe=False)

    def test_all_accepted_cases_stable_after_repeated_parse_write_cycles(self):
        for case in CASES:
            if not case['accepted']:
                continue
            raw = case['metadata_json']
            for cycle in range(3):
                task = self.parsed(raw)
                with self.subTest(case=case['id'], cycle=cycle):
                    self.assertEqual(task.metadata.get('model_override'), case['inspection'])
                encoded = serialize_metadata(task.metadata)
                if cycle:
                    self.assertEqual(encoded, raw)
                raw = encoded

    def test_seeded_arbitrary_scalar_strings_round_trip(self):
        rng = random.Random(1302)
        for case in range(100):
            points = [rng.randrange(1, 0x110000) for _ in range(40)]
            spec = 'x' + ''.join(chr(point) for point in points if not 0xD800 <= point <= 0xDFFF)
            value = metadata(spec)
            with self.subTest(case=case):
                self.assertEqual(self.parsed(serialize_metadata(value)).metadata, value)

    def test_all_existing_metadata_fields_retain_their_validation(self):
        for field, value in (('requires', '01.02'), ('after', ['01.02', '01.02']),
                             ('priority', True), ('unit', 'UPPER'), ('parent', 'invalid'),
                             ('aliases', {}), ('labels', {}), ('unknown', 'x')):
            value = dict(metadata(), **{field: value})
            with self.subTest(field=field), self.assertRaises(TaskError):
                serialize_metadata(value)

    def test_parser_and_serializer_do_not_discover_or_import_providers(self):
        raw = serialize_metadata(metadata('unknown syntax', 'unknown-local'))
        before = {name for name in sys.modules if name.startswith('queuetie.provider_plugins')}
        with mock.patch.object(importlib, 'import_module', side_effect=AssertionError('provider imported')), \
             mock.patch.object(importlib.util, 'spec_from_file_location', side_effect=AssertionError('provider loaded')):
            task = self.parsed(raw)
            self.assertEqual(serialize_metadata(task.metadata), raw)
        self.assertEqual(before, {name for name in sys.modules if name.startswith('queuetie.provider_plugins')})

    def test_localized_metadata_rewrite_preserves_other_spans_crlf_and_modes(self):
        value = metadata(' café\r\n<!-- task: {} -->\n模型 ')
        raw = json.dumps(value, indent=2).replace('<', r'\u003c').replace('>', r'\u003e')
        self.install(raw, newline='\r\n')
        path = self.root / 'TASKS.md'
        path.chmod(0o640)
        tracker = Tracker(self.root)
        before = path.read_bytes().decode('utf-8')
        task = tracker.tasks['01.01']
        other = tracker.tasks['01.02'].body
        edit_task(self.root, '01.01', changes={'priority': 7})
        updated = Tracker(self.root)
        now = path.read_bytes().decode('utf-8')
        replacement = serialize_metadata(dict(task.metadata, priority=7), ident='01.01')
        self.assertEqual(now, before[:task.metadata_start] + replacement + before[task.metadata_end:])
        self.assertEqual(updated.tasks['01.02'].body, other)
        self.assertEqual(updated.tasks['01.01'].metadata['model_override'], value['model_override'])
        self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o640)
        self.assertNotIn('\n', now.replace('\r\n', ''))

    def test_pure_splice_keeps_unrelated_body_bytes_without_publishing(self):
        self.install(json.dumps(metadata('  café\n')))
        tracker = Tracker(self.root)
        before = self.files()
        changed = _edited_catalogue(tracker, ['01.01'], {'priority': 2})
        self.assertEqual(before, self.files())
        tasks = read_tasks(self.root / 'TASKS.md', text=changed)
        self.assertEqual(tasks['01.01'].metadata['model_override'], metadata('  café\n')['model_override'])
        self.assertEqual(tasks['01.02'].body, tracker.tasks['01.02'].body)

    def test_title_and_description_edits_do_not_reencode_unchanged_pair(self):
        self.install(json.dumps(metadata('café'), ensure_ascii=False, indent=2))
        before = Tracker(self.root)
        old = before.tasks['01.01']
        raw = before.catalogue_text[old.metadata_start:old.metadata_end]
        for changes in ({'title': 'New title'}, {'description': 'Changed description.'}):
            edit_task(self.root, '01.01', changes=changes)
            tracker = Tracker(self.root)
            task = tracker.tasks['01.01']
            self.assertEqual(tracker.catalogue_text[task.metadata_start:task.metadata_end], raw)

    def test_noop_edit_does_not_canonicalize_handwritten_metadata(self):
        self.install(json.dumps(metadata('café'), ensure_ascii=False, indent=2))
        # Align the derived view before taking the no-op publication snapshot.
        self.cli('sync')
        before = self.files()
        edit_task(self.root, '01.01', changes={'priority': 100})
        self.assertEqual(before, self.files())

    def test_all_invalid_corpus_catalogues_block_edits_without_any_publication(self):
        self.setup_tasks()
        tracker = Tracker(self.root)
        original = tracker.catalogue_text
        task = tracker.tasks['01.01']
        path = self.root / 'TASKS.md'
        for case in CASES:
            if case['accepted']:
                continue
            raw = case['metadata_json'].replace('<', r'\u003c').replace('>', r'\u003e')
            atomic_write(path, original[:task.metadata_start] + raw + original[task.metadata_end:])
            before = self.files()
            with self.subTest(case=case['id']), mock.patch('queuetie.operations.publish') as publish:
                with self.assertRaises(TaskError):
                    edit_task(self.root, '01.01', changes={'priority': 2})
                publish.assert_not_called()
                self.assertEqual(before, self.files())

    def test_invalid_proposed_serializer_result_rejected_before_publish(self):
        self.install()
        before = self.files()
        invalid = dict(metadata(), model_override={'provider': 'example'})
        with mock.patch('queuetie.operations.serialize_metadata', return_value=json.dumps(invalid)), \
             mock.patch('queuetie.operations.publish') as publish:
            with self.assertRaises(TaskError):
                edit_task(self.root, '01.01', changes={'priority': 2})
            publish.assert_not_called()
        self.assertEqual(before, self.files())

    def test_corrupt_model_cli_failure_is_structured_and_changes_no_files(self):
        self.install(json.dumps(dict(metadata(), model_override=None)))
        before = self.files()
        for args in (('check',), ('status', '01.01'), ('edit', '01.01', '--priority', '2'), ('sync',)):
            result = self.cli(*args, '--json', expected=2)
            self.assertEqual(result.stdout, '')
            self.assertEqual(json.loads(result.stderr)['error']['code'], 'invalid_data')
            self.assertEqual(before, self.files())

    def test_invalid_utf8_source_rejected_without_replacement(self):
        self.install()
        path = self.root / 'TASKS.md'
        original = path.read_bytes()
        for invalid in (b'\xff', b'\xed\xa0\x80', b'\xc0\x80'):
            path.write_bytes(original.replace(b'opaque', invalid))
            before = self.files()
            with self.subTest(invalid=invalid), self.assertRaises(TaskError):
                read_tasks(path)
            result = self.cli('check', '--json', expected=2)
            self.assertEqual(json.loads(result.stderr)['error']['code'], 'invalid_data')
            self.assertEqual(before, self.files())

    def test_generated_view_parser_keeps_legacy_metadata_false_behavior(self):
        text = catalogue(serialize_metadata(metadata()))
        task = read_tasks(self.root / 'TODO.md', metadata=False, text=text)['01.01']
        self.assertNotIn('model_override', task.metadata)
