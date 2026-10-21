"""Real retained planning decisions, corrupted receipts, and evidence boundaries."""
from copy import deepcopy
import json

from queuetie.disposition_operations import transition_tasks
from queuetie.disposition_state import (intent_digest, latest_decisions,
                                       normalize_reason, validate_current)
from queuetie.errors import TaskError
from queuetie.lifecycle import reopen_task
from queuetie.notes import note_task
from queuetie.operations import change_state, done_task
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker
from queuetie.validation import validate_journal
from test_product import ProductCase


class DispositionStateTests(ProductCase):
    def setUp(self):
        super().setUp()
        self.setup_tasks()

    def transition(self, disposition, *, targets=('01.01',), reason='Decision café\r\n雪', **kwargs):
        return transition_tasks(self.root, list(targets), disposition, reason=reason, **kwargs)

    def assert_corrupt(self, mutate, *, journal=False):
        tracker = Tracker(self.root)
        state = deepcopy(tracker.state)
        mutate(state)
        before = self.files()
        with self.assertRaises(TaskError):
            altered = Tracker(self.root, state=state, catalogue_text=tracker.catalogue_text)
            if journal:
                validate_journal(altered, tracker.file_bytes('done'))
        self.assertEqual(self.files(), before)

    def test_all_six_directions_retain_append_order_and_never_create_completion(self):
        before = Tracker(self.root).file_bytes('done')
        directions = ('unplanned', 'rejected', 'planned', 'rejected', 'unplanned', 'planned')
        for index, disposition in enumerate(directions):
            kwargs = {'placement': {'01.01': 'group-only'}} if disposition == 'planned' else {}
            updated, result = self.transition(disposition, reason=f'Rationale {index}', **kwargs)
            self.assertTrue(result['changed'])
            self.assertFalse(result['event']['completion_evidence'])
            self.assertGreaterEqual(updated.state['schema'], 8)  # 11 once scope history has started (38.02)
        events = Tracker(self.root).state['planning_events']
        self.assertEqual([e['reason'] for e in events], [f'Rationale {i}' for i in range(6)])
        self.assertEqual([e['changes']['01.01']['after'] for e in events], list(directions))
        self.assertEqual(len({e['operation_id'] for e in events}), 6)
        self.assertEqual(Tracker(self.root).file_bytes('done'), before)
        self.assertFalse(Tracker(self.root).tasks['01.01'].done)
        self.assertEqual(Tracker(self.root).state['completions'], {})

    def test_upgrade_preserves_actual_completion_note_and_deferral_evidence(self):
        done_task(self.root, '01.01', message='Original successful work.')
        reopen_task(self.root, '01.01', reason='Further work required')
        note_task(self.root, '01.01', message='Independent observation', request_id='observation-1')
        change_state(self.root, 'defer', ident='01.01', reason='Wait for decision')
        before = Tracker(self.root)
        updated, result = self.transition('unplanned', actions={'cancel_deferrals': ['01.01']})
        for key in ('completions', 'notes', 'lifecycle', 'selections'):
            self.assertEqual(updated.state[key], before.state[key])
        self.assertEqual(updated.state['deferral_events'][:-1], before.state['deferral_events'])
        self.assertEqual(updated.state['deferral_events'][-1]['record'], before.state['deferrals']['01.01'])
        self.assertEqual(updated.state['deferral_events'][-1]['operation'], 'undefer')
        self.assertEqual(Tracker(self.root).file_bytes('done'), before.file_bytes('done'))
        event = result['event']
        self.assertEqual(event['cycle_context']['01.01']['cycles'],
                         [before.state['completions']['01.01'][0]['cycle']])
        self.assertEqual(event['cycle_context']['01.01']['lifecycle_count'], 1)
        self.assertEqual(event['actions']['effects']['cancel_deferrals']['01.01'],
                         {'before': before.state['deferrals']['01.01'], 'after': None})

    def test_reopen_has_a_separate_real_correction_and_preserves_successful_cycle(self):
        done_task(self.root, '01.01', message='Past success remains evidence.')
        before = Tracker(self.root)
        updated, result = self.transition('rejected', reason='Changed delivery needs',
                                           actions={'reopen': ['01.01']})
        event = result['event']
        correction = updated.state['lifecycle'][-1]
        self.assertEqual(event['source_context']['correction_id'], correction['operation_id'])
        self.assertNotEqual(event['operation_id'], correction['operation_id'])
        self.assertEqual(correction['operation'], 'reopen')
        self.assertEqual(correction['completion_counts'], {'01.01': 1})
        self.assertTrue(event['cycle_context']['01.01']['complete'])
        self.assertFalse(event['source_context']['postconditions']['01.01']['complete'])
        self.assertEqual(updated.state['completions'], before.state['completions'])
        self.assertEqual(Tracker(self.root).file_bytes('done'), before.file_bytes('done'))
        self.assert_corrupt(lambda s: s['planning_events'][0]['source_context'].__setitem__('correction_id', '0' * 32))
        self.assert_corrupt(lambda s: s['planning_events'][0]['cycle_context']['01.01'].__setitem__('lifecycle_count', 5))

    def test_history_is_detached_and_separates_decisions_from_completion(self):
        note_task(self.root, '01.01', message='Research observation')
        self.transition('rejected', reason='Original rejection')
        self.transition('unplanned', reason='Reconsider the proposal')
        result = Tracker(self.root).status('01.01', history=True)
        self.assertEqual([e['operation'] for e in result['history']], ['note'])
        self.assertEqual([e['reason'] for e in result['planning_history']],
                         ['Original rejection', 'Reconsider the proposal'])
        self.assertEqual(result['planning_decision']['reason'], 'Reconsider the proposal')
        self.assertTrue(all(e['operation'] == 'planning' and e['completion_evidence'] is False
                            for e in result['planning_history']))
        result['planning_history'][0]['changes']['01.01']['after'] = 'planned'
        result['planning_decision']['reason'] = 'Overwritten local copy'
        fresh = Tracker(self.root).status('01.01', history=True)
        self.assertEqual(fresh['planning_history'][0]['changes']['01.01']['after'], 'rejected')
        self.assertEqual(fresh['planning_decision']['reason'], 'Reconsider the proposal')

    def test_mixed_transition_and_amendment_noops_preserve_the_applicable_reason(self):
        self.transition('rejected', reason='Already explained')
        first = latest_decisions(Tracker(self.root).state)['01.01']['operation_id']
        self.transition('rejected', targets=('01.01', '01.02'), reason='Second explanation')
        latest = latest_decisions(Tracker(self.root).state)
        self.assertEqual(latest['01.01']['operation_id'], first)
        self.assertEqual(latest['01.02']['reason'], 'Second explanation')
        second = latest['01.02']['operation_id']
        self.transition('rejected', targets=('01.01', '01.02'), reason='Second explanation', amend_reason=True)
        latest = latest_decisions(Tracker(self.root).state)
        self.assertEqual(latest['01.01']['reason'], 'Second explanation')
        self.assertEqual(latest['01.02']['operation_id'], second)
        before = self.files()
        updated, result = self.transition('rejected', targets=('01.01', '01.02'),
                                           reason='Second explanation', amend_reason=True)
        self.assertFalse(result['changed'])
        self.assertEqual(self.files(), before)
        self.assertEqual(len(updated.state['planning_events']), 3)

    def test_normalization_is_lossless_inside_the_reason_and_rejects_invalid_text(self):
        text = '  \t café\u0301\r\n雪\t🙂  '
        self.assertEqual(normalize_reason(text), 'café\u0301\r\n雪\t🙂')
        self.assertIsNone(normalize_reason(None, optional=True))
        for invalid in (None, '', '\t \r\n', 1, False, [], {}, 'bad\0text', '\ud800'):
            with self.subTest(invalid=repr(invalid)), self.assertRaises(TaskError):
                normalize_reason(invalid)
        self.transition('rejected', reason=text)
        self.assertEqual(Tracker(self.root).state['planning_events'][0]['reason'], text.strip())

    def test_strict_event_fields_and_wrong_types_are_reported_as_data_errors(self):
        self.transition('rejected', request_id='decision-1')
        mutations = [('operation', 'done'), ('kind', []), ('operation_id', []), ('request_id', '\u2603'),
                     ('recorded_at', '2026-02-30T01:00:00+00:00'), ('head', 'invented'),
                     ('targets', [None]), ('changes', []), ('reason', None), ('reason', '\udfff'),
                     ('actions', {}), ('placement', []), ('cycle_context', []),
                     ('source_context', {}), ('completion_evidence', True)]
        for key, value in mutations:
            with self.subTest(field=key, value=repr(value)):
                self.assert_corrupt(lambda s, k=key, v=value: s['planning_events'][0].__setitem__(k, v))
        self.assert_corrupt(lambda s: s['planning_events'][0].__setitem__('ordinal', 1))
        self.assert_corrupt(lambda s: s['planning_events'][0]['changes']['01.01'].__setitem__('changed', False))
        self.assert_corrupt(lambda s: s['planning_events'][0]['source_context']['request'].__setitem__('reason', 'Altered'))

    def test_noncontiguous_history_and_missing_current_decisions_fail_without_repair(self):
        self.transition('unplanned')
        self.transition('rejected', reason='Explicit rejection')
        self.assert_corrupt(lambda s: s['planning_events'][1]['changes']['01.01'].__setitem__('before', 'planned'))
        self.assert_corrupt(lambda s: s['planning_events'].clear())
        before = self.files()
        tracker = Tracker(self.root)
        catalogue = tracker.catalogue_text.replace('"disposition": "rejected"', '"disposition": "unplanned"')
        with self.assertRaisesRegex(TaskError, 'disagree'):
            Tracker(self.root, state=deepcopy(tracker.state), catalogue_text=catalogue)
        self.assertEqual(self.files(), before)

    def test_request_ids_are_project_wide_in_both_directions(self):
        note_task(self.root, '01.01', message='Observation', request_id='observation')
        before = self.files()
        with self.assertRaises(TaskError) as error:
            self.transition('rejected', request_id='observation')
        self.assertEqual(error.exception.code, 'conflict')
        self.assertEqual(self.files(), before)
        self.transition('rejected', request_id='decision')
        before = self.files()
        with self.assertRaises(TaskError) as error:
            note_task(self.root, '01.02', message='A different observation', request_id='decision')
        self.assertEqual(error.exception.code, 'conflict')
        self.assertEqual(self.files(), before)
        self.assert_corrupt(lambda s: s['planning_events'][0].__setitem__('operation_id', s['notes'][0]['operation_id']))

    def test_retry_rejects_selection_and_wait_cycles_even_after_current_state_returns(self):
        self.transition('unplanned')
        arguments = {'reason': 'Fresh commitment', 'placement': {'01.01': 'group-only'},
                     'request_id': 'commit-1'}
        self.transition('planned', **arguments)
        note_task(self.root, '01.02', message='An unrelated observation')
        _, result = self.transition('planned', **arguments)
        self.assertTrue(result['already_applied'])
        change_state(self.root, 'select', ident='01.01')
        change_state(self.root, 'select', clear=True)
        before = self.files()
        with self.assertRaises(TaskError) as error:
            self.transition('planned', **arguments)
        self.assertEqual(error.exception.code, 'conflict')
        self.assertEqual(self.files(), before)
        self.transition('unplanned', reason='Further review')
        arguments['request_id'] = 'commit-2'
        self.transition('planned', **arguments)
        change_state(self.root, 'defer', ident='01.01', reason='A temporary wait')
        change_state(self.root, 'undefer', ident='01.01')
        before = self.files()
        with self.assertRaises(TaskError) as error:
            self.transition('planned', **arguments)
        self.assertEqual(error.exception.code, 'conflict')
        self.assertEqual(self.files(), before)

    def test_captured_eligibility_history_counts_cannot_reference_missing_events(self):
        self.transition('unplanned')
        for field in ('selection_count', 'deferral_count', 'lifecycle_count'):
            for value in (-1, True, None, 999):
                with self.subTest(field=field, value=value):
                    self.assert_corrupt(lambda s, k=field, v=value:
                        s['planning_events'][0]['source_context']['postconditions']['01.01'].__setitem__(k, v))

    def test_cycle_bindings_reference_retained_journal_entries_and_order(self):
        done_task(self.root, '01.01', message='First accepted cycle')
        reopen_task(self.root, '01.01', reason='Correct first cycle')
        done_task(self.root, '01.01', message='Second accepted cycle')
        self.transition('rejected', actions={'reopen': ['01.01']})
        def reorder(state):
            event = state['planning_events'][0]
            event['cycle_context']['01.01']['cycles'].reverse()
            event['source_context']['postconditions']['01.01']['completion_cycles'].reverse()
        self.assert_corrupt(reorder, journal=True)
        def missing(state):
            event = state['planning_events'][0]
            event['cycle_context']['01.01']['cycles'][0] = '0' * 32
            event['source_context']['postconditions']['01.01']['completion_cycles'][0] = '0' * 32
        self.assert_corrupt(missing, journal=True)

    def test_schema_eight_rejects_receipt_edits_even_after_an_integrity_rehash(self):
        from unittest import mock
        writes = []
        def writer(path, text):
            if path.name == 'TASKS.md':
                raise OSError('stop after durable planning intent')
            writes.append(path.name)
            atomic_write(path, text)
        with mock.patch('queuetie.operations.atomic_write', side_effect=writer):
            with self.assertRaises(OSError):
                self.transition('rejected', request_id='recoverable')
        self.assertIn('task-state.json', writes)
        path = self.root / 'task-state.json'
        state = json.loads(path.read_text())
        self.assertIsNotNone(state['pending_planning'])
        altered = deepcopy(state)
        receipt = altered['pending_planning']
        receipt['edits'][0]['after'] = receipt['edits'][0]['after'].replace('rejected', 'unplanned')
        receipt['intent_sha256'] = intent_digest(receipt)
        atomic_write(path, json.dumps(altered))
        before = self.files()
        with self.assertRaises(TaskError):
            change_state(self.root, 'sync')
        self.assertEqual(self.files(), before)
        atomic_write(path, json.dumps(state))
        change_state(self.root, 'sync')
        self.assertEqual(Tracker(self.root).tasks['01.01'].disposition, 'rejected')
        self.assertEqual(len(Tracker(self.root).state['planning_events']), 1)

    def test_legacy_storage_remains_readable_but_cannot_fabricate_a_transition(self):
        from disposition_storage_support import store
        store(self.root, 'unplanned')
        tracker = Tracker(self.root)
        self.assertLess(tracker.state['schema'], 8)
        self.assertEqual(tracker.tasks['01.01'].disposition, 'unplanned')
        validate_current(tracker)
        before = self.files()
        with self.assertRaises(TaskError):
            validate_current(tracker, strict=True)
        with self.assertRaises(TaskError):
            self.transition('rejected')
        self.assertEqual(self.files(), before)
