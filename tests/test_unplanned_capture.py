"""26.01: native capture has review provenance and no delivery commitment."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile

from queuetie.errors import TaskError
from queuetie.notes import note_task
from queuetie.operations import add_task, change_state, done_task, edit_task, initialize
from queuetie.sequence_ops import change_sequence
from queuetie.tracker import Tracker
from queuetie.validation import check_project
from disposition_storage_support import (PAIR, catalogue, forbid_providers, managed,
                                         metadata, safe_json)
from test_product import ProductCase


EMPTY_MEMBERSHIP = {'group_gates': [], 'sequence': None}


class UnplannedCaptureTests(ProductCase):
    def capture(self, ident=None, **kwargs):
        return add_task(self.root, ident, title=kwargs.pop('title', 'Retained idea café 雪'),
                        disposition='unplanned', **kwargs)

    def refused(self, operation):
        before = managed(self.root)
        with self.assertRaises(TaskError) as caught:
            operation()
        self.assertEqual(managed(self.root), before)
        return caught.exception

    def assert_capture(self, tracker, ident, *, reason=None):
        detail = tracker.status(ident)
        history = tracker.status(ident, history=True)
        self.assertEqual(detail['disposition'], 'unplanned')
        self.assertFalse(detail['complete'])
        self.assertFalse(detail['selectable'])
        self.assertEqual(detail['delivery_membership'], EMPTY_MEMBERSHIP)
        self.assertEqual(len(history['planning_history']), 1)
        event, = history['planning_history']
        self.assertEqual(event['kind'], 'creation')
        self.assertEqual(event['targets'], [ident])
        self.assertEqual(event['changes'][ident],
                         {'before': None, 'after': 'unplanned', 'changed': True})
        self.assertEqual(event['reason'], reason)
        self.assertFalse(event['completion_evidence'])
        self.assertEqual(event['cycle_context'][ident],
                         {'completion_count': 0, 'cycles': [], 'lifecycle_count': 0, 'complete': False})
        self.assertEqual(event['source_context']['postconditions'][ident],
                         {'complete': False, 'selection': None, 'deferral': None, 'membership': None,
                          'selection_count': 0, 'deferral_count': 0, 'lifecycle_count': 0,
                          'completion_cycles': []})
        self.assertFalse(any(event['actions']['requested'].values()))
        self.assertFalse(any(event['source_context']['impact'][key]
                             for key in ('gates', 'sequences', 'reopen', 'dependency_changes')))
        self.assertNotIn(ident, tracker.state['completions'])
        self.assertNotIn(ident, tracker.state['deferrals'])
        self.assertNotIn(ident, tracker.sequence_membership)
        return {**detail, 'history': history['history']}

    def test_explicit_capture_records_real_creation_and_exact_identity_without_providers(self):
        initialize(self.root)
        original_done = Tracker(self.root).file_bytes('done')
        reason = '  Review café\r\nwithout a delivery promise.  '
        description = 'Preserve café 雪.  \n\nA separate paragraph.'
        with forbid_providers():
            result = self.capture('07.001', description=description, aliases=['retained-idea'],
                                  labels=['Research', 'review'], model_override=deepcopy(PAIR),
                                  priority=0, reason=reason)
            self.assertEqual(result.added_task, '07.001')
            tracker = Tracker(self.root)
            detail = self.assert_capture(tracker, '07.001', reason=reason.strip())
            self.assertEqual(tracker.resolve_id('retained-idea'), '07.001')
            self.assertEqual(detail['description'], description)
            self.assertEqual(detail['model_override'], PAIR)
            self.assertEqual(set(detail['labels']), {'research', 'review'})
            self.assertEqual(detail['history'], [])
            self.assertEqual(tracker.state['notes'], [])
            self.assertEqual(tracker.file_bytes('done'), original_done)
            self.assertIsNone(tracker.state['current'])
            self.assertIsNone(tracker.state['pending_planning'])
            check_project(tracker, generated=True, strict_evidence=True)

    def test_explicit_auto_group_and_parent_alias_capture_preserve_closed_numeric_gate(self):
        initialize(self.root)
        add_task(self.root, '01.01', title='Completed organizational parent', aliases=['parent'])
        add_task(self.root, 'G01.1', title='Closed scope')
        change_sequence(self.root, 'add', 'delivered', title='Prior delivery', items=['01.01', 'G01.1'])
        done_task(self.root, '01.01', message='The actual parent implementation passed.')
        done_task(self.root, 'G01.1', message='The original scope passed its acceptance.')
        before = Tracker(self.root)
        ledger = deepcopy(before.state['completions'])
        closure = before.sequence_status('delivered')['closure']
        with forbid_providers():
            explicit = self.capture('01.10', parent='parent').added_task
            automatic = self.capture().added_task
            grouped = self.capture(group='02').added_task
            child = self.capture(parent='parent', aliases=['captured-child']).added_task
        self.assertEqual((explicit, automatic, grouped, child),
                         ('01.10', '01.11', '02.01', '01.01.01'))
        tracker = Tracker(self.root)
        for ident in (explicit, automatic, grouped, child):
            self.assert_capture(tracker, ident)
        self.assertEqual(tracker.tasks[child].parent, '01.01')
        self.assertEqual(tracker.resolve_id('captured-child'), child)
        self.assertEqual(tracker.tasks[explicit].parent, '01.01')
        self.assertEqual(tracker.state['completions'], ledger)
        self.assertEqual(tracker.state['lifecycle'], before.state.get('lifecycle', []))
        self.assertEqual(tracker.file_bytes('done'), before.file_bytes('done'))
        self.assertEqual(tracker.sequence_status('delivered')['closure'], closure)
        self.assertEqual(tracker.sequences['delivered'].items, ('01.01', 'G01.1'))
        self.assertEqual([row['task'] for row in tracker.status('G01.1')['dependencies']], ['01.01'])
        self.assertTrue(tracker.tasks['G01.1'].done)
        check_project(tracker, generated=True, strict_evidence=True)

    def test_empty_gate_scope_does_not_fabricate_gate_or_feature_completion(self):
        initialize(self.root)
        add_task(self.root, 'G03.1', title='Unaccepted gate')
        self.capture('03.01')
        tracker = Tracker(self.root)
        self.assertEqual(tracker.status('G03.1')['dependencies'], [])
        self.assertFalse(tracker.tasks['G03.1'].done)
        self.assertFalse(tracker.tasks['03.01'].done)
        self.assertEqual(tracker.state['completions'], {})
        self.assertEqual(tracker.state['lifecycle'], [])

    def test_ordinary_creation_stays_planned_and_invalid_dispositions_fail_without_writes(self):
        initialize(self.root)
        for ident, options in (('01.01', {}), ('01.02', {'disposition': 'planned'})):
            add_task(self.root, ident, title='Ordinary commitment', **options)
            self.assertEqual(Tracker(self.root).tasks[ident].disposition, 'planned')
            self.assertIsNone(Tracker(self.root).status(ident)['planning_decision'])
        for disposition in ('rejected', 'UNPLANNED', '', None, False, 1, [], {}):
            with self.subTest(disposition=repr(disposition)):
                self.refused(lambda: add_task(self.root, '02.01', title='Invalid', disposition=disposition))
        self.refused(lambda: add_task(self.root, '02.01', title='Contradictory', reason='Not a capture'))
        self.assertEqual(set(Tracker(self.root).tasks), {'01.01', '01.02'})

    def test_capture_rejects_delivery_placement_gate_objects_and_mixed_joint_units_atomically(self):
        initialize(self.root)
        add_task(self.root, '01.01', title='Existing commitment', unit='planned-unit')
        change_sequence(self.root, 'add', 'delivery', title='Delivery', items=['01.01'])
        for preview in (False, True):
            calls = (lambda: self.capture('02.01', in_sequence='delivery', dry_run=preview),
                     lambda: self.capture('G02.1', dry_run=preview),
                     lambda: self.capture('02.01', unit='planned-unit', dry_run=preview))
            for call in calls:
                with self.subTest(preview=preview, operation=call):
                    self.refused(call)
        self.capture('03.01', unit='review-unit')
        self.refused(lambda: add_task(self.root, '03.02', title='Mixed commitment', unit='review-unit'))
        self.refused(lambda: change_sequence(self.root, 'edit', 'delivery', items=['01.01', '03.01']))
        self.assertEqual(Tracker(self.root).sequences['delivery'].items, ('01.01',))

    def test_whole_unplanned_unit_remains_review_only_with_independent_creation_history(self):
        initialize(self.root)
        self.capture('04.01', unit='review-unit', aliases=['first-idea'])
        self.capture('04.02', unit='review-unit', aliases=['second-idea'])
        tracker = Tracker(self.root)
        self.assertEqual(tracker.tasks['04.01'].key, tracker.tasks['04.02'].key)
        self.assert_capture(tracker, '04.01')
        self.assert_capture(tracker, '04.02')
        self.assertEqual(len(tracker.state['planning_events']), 2)
        self.assertEqual(tracker.plan()['forecast'], [])
        self.assertEqual(tracker.pending_units(), {})
        self.assertEqual(tracker.plan()['review_count'], 2)
        check_project(tracker, generated=True, strict_evidence=True)

    def test_all_unplanned_queue_and_optional_overrides_never_authorize_execution(self):
        initialize(self.root, optional_groups=['90'])
        self.capture('01.01', aliases=['idea'], priority=0)
        self.capture('90.01', aliases=['optional-idea'], priority=0)
        before = managed(self.root)
        for included in (False, True):
            with self.subTest(include_optional=included), forbid_providers():
                tracker = Tracker(self.root, include_optional=included)
                plan = tracker.plan(100)
                self.assertEqual(plan['forecast'], [])
                self.assertEqual(plan['ready'], [])
                self.assertEqual(plan['deferred'], [])
                self.assertEqual(plan['queue_status'], 'no-planned-work')
                self.assertEqual(plan['pending_tasks'], 0)
                self.assertEqual(plan['review_count'], 2)
                self.assertEqual(tracker.next_task()['selection_status'], 'no-planned-work')
                self.assertIsNone(tracker.next_task()['task'])
                for ident in ('idea', 'optional-idea'):
                    self.refused(lambda: change_state(self.root, 'select', ident=ident,
                                 reason='Explicit priority override', include_optional=included))
                    self.refused(lambda: change_state(self.root, 'defer', ident=ident,
                                 reason='Attempt indefinite wait', indefinite=True, include_optional=included))
                    self.refused(lambda: change_state(self.root, 'defer', ident=ident,
                                 reason='Attempt expired wait', until='2000-01-01', include_optional=included))
                    self.refused(lambda: done_task(self.root, ident, message='Cannot claim implementation',
                                 include_optional=included))
                    self.refused(lambda: done_task(self.root, ident, no_message=True, dry_run=True,
                                 include_optional=included))
        self.assertEqual(managed(self.root), before)

    def test_captured_priority_cannot_displace_a_real_planned_deferred_fallback(self):
        initialize(self.root)
        self.capture('01.01', priority=0)
        add_task(self.root, '02.01', title='Actual planned wait', priority=1000)
        change_state(self.root, 'defer', ident='02.01', reason='Wait for external delivery', indefinite=True)
        tracker = Tracker(self.root)
        self.assertEqual([i for row in tracker.plan(100)['forecast'] for i in row['tasks']], ['02.01'])
        self.assertTrue(tracker.plan(1)['forecast'][0]['fallback'])
        with self.assertRaises(TaskError) as caught:
            tracker.next_task()
        self.assertEqual(caught.exception.details['task'], '02.01')
        self.assertEqual(caught.exception.details['selection_status'], 'deferred')
        change_state(self.root, 'undefer', ident='02.01')
        self.assertEqual(Tracker(self.root).next_task()['task'], '02.01')

    def test_description_model_labels_alias_parent_and_note_edits_retain_capture_provenance(self):
        initialize(self.root)
        add_task(self.root, '08.01', title='Organizational parent', aliases=['parent'])
        self.capture('01.01', aliases=['idea'], model_override=deepcopy(PAIR), reason='Retain for research')
        original = Tracker(self.root)
        with forbid_providers():
            edit_task(self.root, 'idea', changes={'description': 'Reviewed prose café.', 'labels': ['reviewed'],
                      'parent': 'parent', 'priority': 0, 'aliases': ['renamed-idea']})
            pair = {'provider': 'still-unavailable', 'spec': '  Revised café\r\n\trequest 🧠  '}
            edit_task(self.root, 'renamed-idea', changes={'model_override': pair})
            note_task(self.root, 'renamed-idea', message='Reviewed, still not an implementation commitment.')
            tracker = Tracker(self.root)
            self.assert_capture(tracker, '01.01', reason='Retain for research')
            self.assertEqual(tracker.state['planning_events'], original.state['planning_events'])
            self.assertEqual(tracker.tasks['01.01'].model_override, pair)
            self.assertEqual(tracker.tasks['01.01'].parent, '08.01')
            self.assertEqual(tracker.tasks['01.01'].description, 'Reviewed prose café.')
            self.assertEqual(tracker.tasks['01.01'].labels, ['reviewed'])
            self.assertEqual(len(tracker.state['notes']), 1)
            self.assertEqual(tracker.file_bytes('done'), original.file_bytes('done'))
            check_project(tracker, generated=True, strict_evidence=True)

    def test_unrelated_selected_planned_work_and_history_survive_capture(self):
        initialize(self.root)
        add_task(self.root, '02.01', title='Selected delivery')
        change_state(self.root, 'select', ident='02.01')
        note_task(self.root, '02.01', message='Existing delivery observation.')
        before = Tracker(self.root)
        self.capture('01.01', requires=['02.01'], after=['02.01'], reason='Record a dependent idea')
        tracker = Tracker(self.root)
        for field in ('current', 'selections', 'deferrals', 'notes', 'completions', 'lifecycle'):
            self.assertEqual(tracker.state[field], before.state[field])
        self.assertEqual(tracker.status('01.01')['metadata']['requires'], ['02.01'])
        self.assertEqual(tracker.status('01.01', dependencies=True)['prerequisites'], [])
        self.assertEqual(tracker.status('02.01', dependencies=True)['dependants'], [])

    def test_init_adopts_complete_capture_and_notes_without_rewriting_native_provenance(self):
        initialize(self.root)
        self.capture('01.01', aliases=['idea'], model_override=deepcopy(PAIR), reason='Native captured reason')
        note_task(self.root, 'idea', message='Native retained note.')
        original = Tracker(self.root)
        with tempfile.TemporaryDirectory(prefix='queuetie-capture-import-') as directory:
            imported = Path(directory)
            for name in ('TASKS.md', 'task-state.json', 'DONE.md'):
                (imported / name).write_bytes((self.root / name).read_bytes())
            originals = {name: (imported / name).read_bytes()
                         for name in ('TASKS.md', 'task-state.json', 'DONE.md')}
            with forbid_providers():
                adopted = initialize(imported)
                self.assert_capture(adopted, '01.01', reason='Native captured reason')
                self.assertEqual(adopted.state, original.state)
                self.assertEqual(adopted.tasks['01.01'].model_override, PAIR)
                check_project(adopted, generated=True, strict_evidence=True)
            self.assertEqual({name: (imported / name).read_bytes() for name in originals}, originals)
            before = managed(imported)
            initialize(imported)
            self.assertEqual(managed(imported), before)

    def test_legacy_import_defaults_planned_and_retains_unknown_unplanned_provenance_honestly(self):
        for value in (None, 'unplanned'):
            with self.subTest(value=value), tempfile.TemporaryDirectory(prefix='queuetie-legacy-capture-') as directory:
                root = Path(directory)
                raw = metadata(aliases=['legacy-idea'], model_override=deepcopy(PAIR))
                if value is not None:
                    raw['disposition'] = value
                text = catalogue(safe_json(raw))
                (root / 'TASKS.md').write_text(text, encoding='utf-8')
                with forbid_providers():
                    adopted = initialize(root)
                    detail = adopted.status('legacy-idea', history=True)
                    self.assertEqual(detail['disposition'], value or 'planned')
                    self.assertIsNone(detail['planning_decision'])
                    self.assertEqual(detail['planning_history'], [])
                    self.assertEqual(adopted.state.get('planning_events', []), [])
                    self.assertEqual(adopted.state.get('completions', {}), {})
                    self.assertEqual(adopted.tasks['01.01'].model_override, PAIR)
                self.assertEqual((root / 'TASKS.md').read_text(encoding='utf-8'), text)

    def test_schema_eight_orphaned_unplanned_import_is_refused_without_inventing_a_decision(self):
        initialize(self.root)
        self.capture('01.01', reason='Real decision whose receipt must be retained')
        original = Tracker(self.root)
        state = deepcopy(original.state)
        self.assertGreaterEqual(state['schema'], 8)
        state['planning_events'] = []
        with tempfile.TemporaryDirectory(prefix='queuetie-orphan-capture-') as directory:
            imported = Path(directory)
            (imported / 'TASKS.md').write_bytes(original.file_bytes('tasks'))
            (imported / 'task-state.json').write_text(json.dumps(state), encoding='utf-8')
            before = {path.name: path.read_bytes() for path in imported.iterdir()}
            with forbid_providers(), self.assertRaises(TaskError):
                initialize(imported)
            self.assertEqual({path.name: path.read_bytes() for path in imported.iterdir()
                              if path.name != '.task-state.lock'}, before)
            self.assertFalse((imported / 'queuetie.toml').exists())
