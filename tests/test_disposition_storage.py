"""24.02: native metadata, canonical output and no-publication validation."""
from __future__ import annotations
from copy import deepcopy
import importlib
import importlib.metadata
import importlib.util
import json
from pathlib import Path
from unittest import mock

from queuetie.catalogue import read_tasks, validate_metadata, serialize_metadata
from queuetie.dispositions import DISPOSITIONS, DEFAULT_DISPOSITION, validate_disposition
from queuetie.errors import TaskError
from queuetie.operations import initialize, edit_task, change_state
from queuetie.storage import atomic_write, decode_json
from queuetie.tracker import Tracker
from queuetie.validation import check_project
from disposition_storage_support import (PAIR, metadata, catalogue, safe_json, store,
                                         create, managed, forbid_providers)
from test_product import ProductCase


class DispositionStorageTests(ProductCase):
    def parse(self, raw, **kwargs):
        return read_tasks(self.root/'TASKS.md', text=catalogue(raw, **kwargs))['01.01']

    def test_exact_values_match_frozen_contract(self):
        contract = json.loads((Path(__file__).parent/'fixtures/planning_dispositions/contract.json').read_text())
        self.assertEqual(DISPOSITIONS, frozenset(contract['values']))
        self.assertEqual(DEFAULT_DISPOSITION, contract['absent'])
        self.assertEqual(contract['canonical_planned'], 'omit')
        for value in DISPOSITIONS:
            self.assertEqual(validate_disposition(value), value)

    def test_missing_is_planned_without_inserting_metadata(self):
        task = self.parse(safe_json(metadata()))
        self.assertEqual(task.disposition, 'planned')
        self.assertNotIn('disposition', task.metadata)
        self.assertEqual(task.metadata, metadata())

    def test_explicit_values_preserve_read_representation_and_raw_spans(self):
        for value in DISPOSITIONS:
            raw = safe_json(metadata(disposition=value))
            text = catalogue(raw, newline='\r\n')
            task = self.parse(raw, newline='\r\n')
            self.assertEqual(task.disposition, value)
            self.assertEqual(task.metadata['disposition'], value)
            self.assertEqual(text[task.metadata_start:task.metadata_end], raw)
            self.assertEqual(text[task.start:task.end].rstrip(), task.body)
            self.assertEqual(task.description, 'Keep prose.')

    def test_canonical_output_omits_only_planned_and_does_not_mutate_input(self):
        for value in (None, 'planned', 'unplanned', 'rejected'):
            entry = metadata(model_override=deepcopy(PAIR), aliases=['idea'], parent='01.02')
            if value is not None:
                entry['disposition'] = value
            before = deepcopy(entry)
            encoded = serialize_metadata(entry)
            parsed = self.parse(encoded)
            expected = deepcopy(entry)
            if value == 'planned':
                expected.pop('disposition')
            self.assertEqual(parsed.metadata, expected)
            self.assertEqual(parsed.disposition, value or 'planned')
            self.assertEqual(entry, before)
            self.assertTrue(encoded.isascii())
            self.assertFalse(any(char in encoded for char in '<>\r\n'))
            self.assertEqual(parsed.model_override, PAIR)

    def test_invalid_types_and_exact_string_variants_are_never_coerced(self):
        for value in (None, True, False, 0, 1, 1.2, [], ['planned'], {}, {'value':'planned'},
                      '', 'Planned', 'PLANNED', ' planned', 'planned ', 'planned\n',
                      'done', 'removed', 'deferred', 'accepted', 'unplanned\0', 'plаnned', '予定'):
            with self.subTest(value=value):
                entry = metadata(disposition=value)
                for fn in (validate_metadata, serialize_metadata):
                    with self.assertRaises(TaskError) as caught:
                        fn(entry)
                    self.assertEqual(caught.exception.code, 'invalid_data')
                with self.assertRaises(TaskError):
                    self.parse(safe_json(entry))

    def test_duplicate_fields_even_identical_or_escaped_fail(self):
        for tail in ('"disposition":"planned","disposition":"rejected"',
                     '"disposition":"planned","disposition":"planned"',
                     '"disposition":"planned","dispos\\u0069tion":"unplanned"'):
            raw = safe_json(metadata())[:-1] + ', ' + tail + '}'
            with self.subTest(tail=tail), self.assertRaisesRegex(TaskError, 'duplicate'):
                self.parse(raw)

    def test_reserved_lookalikes_never_supply_a_second_authority(self):
        for field in ('planning_state', 'planning_disposition'):
            for present in (False, True):
                entry = metadata(**{field:'unplanned'})
                if present:
                    entry['disposition'] = 'planned'
                with self.subTest(field=field, present=present):
                    with self.assertRaises(TaskError):
                        self.parse(safe_json(entry))
                    with self.assertRaises(TaskError):
                        serialize_metadata(entry)

    def test_duplicate_comments_and_malformed_input_still_fail(self):
        raw = safe_json(metadata(disposition='unplanned'))
        valid = catalogue(raw)
        for text in (valid.replace('Keep prose.', '<!-- task: '+raw+' -->'),
                     valid.replace('"unplanned"', 'unplanned'),
                     valid.replace('"unplanned"', 'null'),
                     valid.replace('"unplanned"', '"unplanned'),
                     valid + '\n<!-- task: '+raw+' -->\n'):
            with self.subTest(text=text), self.assertRaises(TaskError):
                read_tasks(self.root/'TASKS.md', text=text)

    def test_structural_read_and_canonical_serialization_are_provider_free(self):
        with forbid_providers():
            with self.assertRaisesRegex(AssertionError, 'discovery'):
                importlib.metadata.entry_points(group='queuetie.providers')
            with self.assertRaisesRegex(AssertionError, 'import'):
                importlib.import_module('queuetie.provider_plugins.codex')
            with self.assertRaisesRegex(AssertionError, 'file loading'):
                importlib.util.spec_from_file_location('opaque', self.root/'provider_plugins/codex.py')
            for disposition in DISPOSITIONS:
                self.assertEqual(self.parse(serialize_metadata(metadata(
                    disposition=disposition, model_override=PAIR))).model_override, PAIR)
            create(self.root)
            check_project(Tracker(self.root), generated=True)

    def test_read_only_does_not_upgrade_or_canonicalize_explicit_default(self):
        create(self.root, value='planned', crlf=True)
        (self.root/'.task-state.lock').unlink()
        before = managed(self.root)
        with forbid_providers():
            tracker = Tracker(self.root)
            self.assertEqual(tracker.state['schema'], 2)
            self.assertEqual(tracker.status('idea')['disposition'], 'planned')
            self.assertEqual(tracker.inventory()['items'][0]['metadata']['disposition'], 'planned')
            check_project(tracker, generated=True)
        self.assertEqual(managed(self.root), before)
        self.assertFalse((self.root/'.task-state.lock').exists())

    def test_authored_metadata_only_canonicalizes_its_addressed_span(self):
        before = create(self.root, value='planned', crlf=True)
        store(self.root, 'planned', ident='01.02')
        before = Tracker(self.root)
        old = before.tasks['01.01']
        entry = deepcopy(old.metadata); entry['priority'] = 7
        expected = (before.catalogue_text[:old.metadata_start] + serialize_metadata(entry) +
                    before.catalogue_text[old.metadata_end:])
        with forbid_providers():
            after = edit_task(self.root, 'idea', changes={'priority':7})
        self.assertEqual(after.catalogue_text, expected)
        self.assertNotIn('disposition', after.tasks['01.01'].metadata)
        self.assertEqual(after.tasks['01.02'].metadata['disposition'], 'planned')
        self.assertEqual(after.tasks['01.02'].body, before.tasks['01.02'].body)
        self.assertEqual(after.config.tasks.stat().st_mode & 0o777, 0o640)

    def test_noop_or_description_edit_does_not_rewrite_explicit_default(self):
        before = create(self.root, value='planned', crlf=True)
        original = before.tasks['01.01'].metadata
        before_files = managed(self.root)
        edit_task(self.root, 'idea', changes={'priority':100})
        self.assertEqual(managed(self.root), before_files)
        changed = edit_task(self.root, 'idea', changes={'description':'Edited prose only.'})
        self.assertEqual(changed.tasks['01.01'].metadata, original)
        self.assertIn('"disposition": "planned"', changed.catalogue_text)

    def test_offplan_fields_survive_ordinary_edits_and_identity_resolution(self):
        create(self.root, value='rejected', custom=True, crlf=True)
        before = Tracker(self.root)
        with forbid_providers():
            after = edit_task(self.root, 'idea', changes={'priority':8, 'title':'New café title',
                                                       'parent':'01.02'})
        task = after.tasks['01.01']
        self.assertEqual(task.disposition, 'rejected')
        self.assertEqual(task.model_override, PAIR)
        self.assertEqual(task.metadata['aliases'], ['idea'])
        self.assertEqual(task.labels, ['review','z'])
        self.assertEqual(task.parent, '01.02')
        self.assertEqual(task.description, before.tasks['01.01'].description)
        self.assertEqual(after.config.done.read_bytes(), before.file_bytes('done'))
        self.assertEqual(after.state, before.state)

    def test_invalid_stored_values_make_edits_previews_and_sync_publish_nothing(self):
        create(self.root)
        path = Tracker(self.root).config.tasks
        original = path.read_bytes()
        for value in (None, [], 'withdrawn'):
            atomic_write(path, original.decode())
            entry = deepcopy(Tracker(self.root).tasks['01.01'].metadata)
            entry['disposition'] = value
            store(self.root, None, raw=safe_json(entry))
            before = managed(self.root)
            for call in (lambda: edit_task(self.root, '01.02', changes={'title':'Do not publish'}),
                         lambda: edit_task(self.root, '01.02', changes={'priority':5}, dry_run=True),
                         lambda: change_state(self.root, 'sync')):
                with self.subTest(value=value), self.assertRaises(TaskError):
                    call()
                self.assertEqual(managed(self.root), before)

    def test_invalid_adopted_catalogue_does_not_create_tracker_files(self):
        path = self.root/'TASKS.md'
        path.write_text(catalogue(safe_json(metadata(disposition=None))))
        before = self.files()
        with self.assertRaises(TaskError):
            initialize(self.root)
        self.assertEqual(self.files(), before)

    def test_public_edit_cannot_bypass_future_transition_validation(self):
        create(self.root)
        before = managed(self.root)
        for value in ('planned', 'unplanned', 'rejected', None):
            with self.subTest(value=value), self.assertRaises(TaskError):
                edit_task(self.root, '01.01', changes={'disposition':value})
            self.assertEqual(managed(self.root), before)
        with self.assertRaises(TaskError):
            edit_task(self.root, '01.01', also=['01.02'], changes={'disposition':'planned'})
        self.assertEqual(managed(self.root), before)

    def test_no_state_map_or_new_event_schema_is_implicitly_created(self):
        tracker = create(self.root)
        state = deepcopy(tracker.state)
        self.assertEqual(state, {'schema':2, 'current':None, 'deferrals':{}, 'selections':[]})
        for field in ('dispositions', 'planning_state', 'planning_disposition', 'planning_events'):
            bad = deepcopy(state); bad[field] = {'01.01':'planned'}
            with self.subTest(field=field), self.assertRaises(TaskError):
                Tracker(self.root, state=bad, catalogue_text=tracker.catalogue_text)
        # Schema 8's typed event and pending receipt validation belongs to 24.03.
        bad = deepcopy(state); bad['schema'] = 8
        with self.assertRaises(TaskError):
            Tracker(self.root, state=bad, catalogue_text=tracker.catalogue_text)
