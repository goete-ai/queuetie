"""25.04 native companion publication and frozen design parity."""
from copy import deepcopy
from itertools import permutations
import json
from pathlib import Path
import tempfile
from unittest import mock

from queuetie.disposition_operations import transition_tasks
from queuetie.disposition_state import latest_decisions
from queuetie.errors import TaskError
from queuetie.notes import note_task
from queuetie.operations import change_state, edit_task, done_task
from queuetie.sequence_transfer_operations import transfer_tasks
from queuetie.sequence_transfer_presentation import human_transfer
from queuetie.sequence_transfers import ACTIONS, propose_transfer
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker
from queuetie.validation import check_project
from sequence_transfer_composition_support import rich, withdrawal, replay_world
from sequence_transfer_support import create, fresh, managed, forbid_providers
from sequence_transfer_graph_support import world, task
from test_product import ProductCase

CORPUS = json.loads((Path(__file__).parent / 'fixtures/sequence_transfers/transfers.json').read_text())


class TransferFrozenCompositionTests(ProductCase):
    def case(self, case):
        tracker = replay_world(self.root, CORPUS['worlds'][case['world']])
        request, expected = deepcopy(case['request']), case['expected']
        original, old_request = managed(self.root), deepcopy(request)
        # The operation owns key validation; the pure graph helper reserves none.
        calls = (lambda: transfer_tasks(self.root, request, dry_run=True),
                 lambda: transfer_tasks(self.root, request))
        with forbid_providers():
            if not expected['accepted']:
                for call in calls:
                    with self.assertRaises(TaskError) as caught:
                        call()
                    self.assertEqual(caught.exception.details.get('reason'), expected['reason'])
                    self.assertEqual(managed(self.root), original)
                return
            _, preview = calls[0]()
            required = {k: sorted(expected.get('required_actions', {}).get(k, [])) for k in ACTIONS}
            self.assertEqual(preview['can_apply'], expected['can_apply'])
            self.assertEqual(preview['changed'], expected['changed'])
            self.assertEqual(preview['required_actions'], required)
            self.assertEqual(managed(self.root), original)
            if not expected['can_apply']:
                with self.assertRaises(TaskError) as caught:
                    calls[1]()
                self.assertEqual(caught.exception.details['reason'], 'reconciliation_required')
                self.assertEqual(managed(self.root), original)
                return
            result, applied = calls[1]()
            self.assertEqual({n: list(s.items) for n, s in result.sequences.items()}, expected['sequences'])
            for ident, value in expected.get('dispositions', {}).items():
                self.assertEqual(result.tasks[ident].disposition, value)
            self.assertEqual(result.config.done.read_bytes(), tracker.config.done.read_bytes())
            for ident, old in tracker.tasks.items():
                for key in old.metadata.keys() - {'disposition'}:
                    self.assertEqual(result.tasks[ident].metadata[key], old.metadata[key])
            if not preview['changed']:
                self.assertEqual(managed(self.root), original)
            check_project(result, generated=True)
            self.assertEqual(request, old_request)


for _case in CORPUS['cases']:
    if _case['request'].get('planning') is not None:
        def bind(case):
            def test(self): self.case(case)
            return test
        setattr(TransferFrozenCompositionTests, 'test_' + _case['id'], bind(_case))


class TransferCompositionTests(ProductCase):
    def refusal(self, request, reason=None):
        before = managed(self.root)
        with self.assertRaises(TaskError) as caught:
            transfer_tasks(self.root, request)
        if reason is not None:
            self.assertEqual(caught.exception.details.get('reason'), reason)
        self.assertEqual(managed(self.root), before)
        return caught.exception

    def direction(self, before, after):
        tracker = create(self.root)
        if before != 'planned':
            tracker, _ = transition_tasks(self.root, ['01.04'], before, reason='Earlier retained decision.')
        old = deepcopy(tracker.state)
        request = fresh(tracker, ['01.04'], 'empty' if after == 'planned' else None,
                        0 if after == 'planned' else None, key=before + '-' + after)
        request['planning'] = dict(targets=['01.04'], disposition=after, reason='Deliberate ' + after)
        original = managed(self.root)
        with forbid_providers(), mock.patch('uuid.uuid4', side_effect=AssertionError('preview reserves no identities')):
            _, preview = transfer_tasks(self.root, request, dry_run=True)
        self.assertEqual(managed(self.root), original)
        self.assertTrue(preview['can_apply'])
        result, applied = transfer_tasks(self.root, dict(request, expected_revision=preview['revision']))
        self.assertEqual(result.tasks['01.04'].disposition, after)
        self.assertEqual(result.state['planning_events'][:-1], old.get('planning_events', []))
        self.assertEqual(result.state['selections'], old['selections'])
        self.assertEqual(result.config.done.read_bytes(), original['DONE.md'][0])
        self.assertEqual(result.tasks['01.04'].model_override, tracker.tasks['01.04'].model_override)
        child = result.state['planning_events'][-1]
        event = result.state['sequence_transfers'][-1]
        self.assertIsNone(child['request_id'])
        self.assertEqual(child['source_context']['composition']['transfer_id'], event['operation_id'])
        self.assertEqual(event['composition']['planning_event'], child)
        self.assertFalse(child['completion_evidence'])
        self.assertEqual(event['after_tasks'], child['source_context']['after_tasks'])
        original = managed(self.root)
        with mock.patch('uuid.uuid4', side_effect=AssertionError('retry reserves no identity')):
            _, replay = transfer_tasks(self.root, request)
        self.assertTrue(replay['already_applied'])
        self.assertEqual(managed(self.root), original)
        check_project(result, generated=True, strict_evidence=True)

    def test_all_companions_publish_one_task_generation_and_preserve_evidence(self):
        before = rich(self.root)
        request = withdrawal(before)
        historical = deepcopy(before.state)
        files = managed(self.root)
        writes = []
        def write(path, text):
            writes.append((path, text)); atomic_write(path, text)
        with forbid_providers(), mock.patch('queuetie.operations.atomic_write', side_effect=write):
            result, report = transfer_tasks(self.root, request)
        self.assertEqual(len([p for p, _ in writes if p == before.config.tasks]), 1)
        self.assertEqual(len(writes), 6)
        self.assertNotIn(before.config.done, [p for p, _ in writes])
        self.assertEqual(result.done, before.done - set(request['actions']['reopen']))
        self.assertIsNone(result.state['current'])
        self.assertNotIn('03.01', result.state['deferrals'])
        self.assertEqual(result.state['deferrals']['09.02'], historical['deferrals']['09.02'])
        self.assertEqual(result.state['deferral_events'][:-1], historical['deferral_events'])
        self.assertEqual(result.state['deferral_events'][-1]['record'], historical['deferrals']['03.01'])
        self.assertEqual(result.state['selections'], historical['selections'])
        self.assertEqual(result.state['completions'], historical['completions'])
        self.assertEqual(result.state['lifecycle'][:-1], historical['lifecycle'])
        self.assertEqual(result.config.done.read_bytes(), files['DONE.md'][0])
        self.assertEqual(result.sequences['alpha'].items, ('G01.1',))
        self.assertEqual(result.catalogue_text[result.sequences['beta'].start:result.sequences['beta'].end],
                         before.catalogue_text[before.sequences['beta'].start:before.sequences['beta'].end])
        self.assertEqual(result.sequences['empty'].items, ())
        for ident, old in before.tasks.items():
            self.assertEqual(result.tasks[ident].model_override, old.model_override)
            self.assertEqual(result.tasks[ident].description, old.description)
            for key in old.metadata.keys() - {'disposition'}:
                self.assertEqual(result.tasks[ident].metadata[key], old.metadata[key])
        child = result.state['planning_events'][-1]
        self.assertEqual(child['reason'], request['planning']['reason'])
        self.assertEqual(result.state['lifecycle'][-1]['reason'], request['reason'])
        self.assertEqual(report['event']['composition']['planning_event'], child)
        self.assertEqual(child['actions']['requested']['detach'], ['01.01'])
        for path in (result.config.tasks, result.config.state, result.config.done):
            self.assertEqual(path.stat().st_mode & 0o777, 0o640)
        self.assertNotIn(b'\n', result.config.tasks.read_bytes().replace(b'\r\n', b''))
        check_project(result, generated=True, strict_evidence=True)

    def test_incomplete_preview_shows_full_diff_but_is_not_permission_to_write(self):
        tracker = rich(self.root)
        request = withdrawal(tracker, consent=False)
        before = managed(self.root)
        with forbid_providers(), mock.patch('uuid.uuid4', side_effect=AssertionError('no preview identities')):
            _, report = transfer_tasks(self.root, request, dry_run=True)
        self.assertFalse(report['can_apply'])
        self.assertFalse(report['decisions_valid'])
        self.assertTrue(report['catalogue_diff'])
        self.assertEqual(report['selection']['after'], None)
        self.assertEqual(report['required_actions'], withdrawal(tracker)['actions'])
        self.assertEqual(report['event'], None)
        self.assertEqual(managed(self.root), before)
        self.refusal(request, 'reconciliation_required')

    def test_missing_and_extra_actions_refuse_without_blanket_reopen(self):
        tracker = rich(self.root)
        for key, ids in withdrawal(tracker)['actions'].items():
            request = withdrawal(tracker)
            request['actions'][key] = ids[:-1]
            with self.subTest(key=key): self.refusal(request, 'reconciliation_required')
        request = withdrawal(tracker)
        request['actions']['reopen'].append('09.01')
        error = self.refusal(request, 'reconciliation_required')
        self.assertEqual(error.details['unexpected_actions']['reopen'], ['09.01'])

    def test_reentry_uses_fresh_destination_and_never_restores_hold_or_selection(self):
        tracker = rich(self.root)
        withdrawn, _ = transfer_tasks(self.root, withdrawal(tracker))
        before = deepcopy(withdrawn.state)
        request = fresh(withdrawn, ['01.01', '03.01'], 'empty', 0, key='reenter')
        request['planning'] = dict(targets=['01.01', '03.01'], disposition='planned', reason='A fresh commitment.')
        request['actions'] = dict(acknowledge_gates=['G01.1'])
        result, _ = transfer_tasks(self.root, request)
        self.assertEqual(result.sequences['empty'].items, ('01.01', '03.01'))
        self.assertEqual(result.sequences['alpha'].items, ('G01.1',))
        self.assertIsNone(result.state['current'])
        self.assertNotIn('03.01', result.state['deferrals'])
        for key in ('completions', 'selections', 'deferral_events', 'lifecycle'):
            self.assertEqual(result.state[key], before[key])
        self.assertEqual(result.state['planning_events'][:-1], before['planning_events'])
        check_project(result, generated=True, strict_evidence=True)

    def test_old_transfer_key_cannot_survive_a_planning_round_trip(self):
        tracker = create(self.root)
        request = fresh(tracker, ['01.04'], None, None, key='withdraw')
        request['planning'] = dict(targets=['01.04'], disposition='unplanned', reason='Original reason.')
        transfer_tasks(self.root, request)
        transition_tasks(self.root, ['01.04'], 'rejected', reason='Intermediate decision.')
        transition_tasks(self.root, ['01.04'], 'unplanned', reason='Original reason.')
        self.refusal(request, 'stale_retry')

    def test_companion_superset_prose_invalidates_review(self):
        tracker = rich(self.root)
        request = withdrawal(tracker)
        _, preview = transfer_tasks(self.root, request, dry_run=True)
        edit_task(self.root, '03.01', changes={'description': 'A newly reviewed companion definition.'})
        self.refusal(dict(request, expected_revision=preview['revision']), 'stale_revision')

    def test_independent_prose_and_note_survive_review_and_exact_retry(self):
        tracker = create(self.root)
        request = fresh(tracker, ['01.04'], None, None, key='independent')
        request['planning'] = dict(targets=['01.04'], disposition='unplanned', reason='Only one decision.')
        _, preview = transfer_tasks(self.root, request, dry_run=True)
        edit_task(self.root, '09.02', changes={'title': 'Independent change retained.'})
        note_task(self.root, '09.02', message='Independent note.')
        result, _ = transfer_tasks(self.root, dict(request, expected_revision=preview['revision']))
        self.assertEqual(result.tasks['09.02'].title, 'Independent change retained.')
        original = managed(self.root)
        _, retry = transfer_tasks(self.root, request)
        self.assertTrue(retry['already_applied'])
        self.assertEqual(managed(self.root), original)

    def test_reopen_can_use_planning_reason_when_root_reason_is_absent(self):
        tracker = rich(self.root)
        request = withdrawal(tracker); request.pop('reason')
        result, _ = transfer_tasks(self.root, request)
        self.assertEqual(result.state['lifecycle'][-1]['reason'], request['planning']['reason'])
        check_project(result, generated=True, strict_evidence=True)

    def test_same_state_noop_does_not_lock_write_reserve_key_or_repair_views(self):
        tracker = create(self.root)
        transition_tasks(self.root, ['01.04'], 'unplanned', reason='Keep original.')
        tracker = Tracker(self.root)
        request = fresh(tracker, ['01.04'], None, None, key='unused-noop')
        request['planning'] = dict(targets=['01.04'], disposition='unplanned', reason='Keep original.')
        tracker.config.todo.write_bytes(tracker.config.todo.read_bytes() + b'\nA deliberately stale view\n')
        original = managed(self.root)
        with mock.patch('queuetie.sequence_transfer_operations.state_lock', side_effect=AssertionError('no write lock')), \
             mock.patch('uuid.uuid4', side_effect=AssertionError('no reservation')):
            result, report = transfer_tasks(self.root, request)
        self.assertFalse(report['changed'])
        self.assertEqual(report['files'], [])
        self.assertEqual(managed(self.root), original)
        self.assertFalse(any(e['request_id'] == 'unused-noop' for e in result.state.get('sequence_transfers', [])))

    def test_legacy_current_without_selection_ledger_is_captured_not_fabricated(self):
        tracker = create(self.root)
        raw = deepcopy(tracker.state)
        raw['current'] = dict(task='01.01', reason='Legacy captured current.', at_commit=None)
        raw['selections'] = []
        atomic_write(tracker.config.state, json.dumps(raw))
        tracker = Tracker(self.root)
        request = fresh(tracker, ['01.01'], None, None)
        request.update(planning=dict(targets=['01.01'], disposition='rejected', reason='Retained rejection.'),
                       actions=dict(clear_selection=['01.01']))
        result, _ = transfer_tasks(self.root, request)
        self.assertEqual(result.state['selections'], [])
        self.assertIsNone(result.state['current'])
        self.assertEqual(result.state['sequence_transfers'][-1]['composition']['actions']['clear_selection']['01.01']['before'], raw['current'])
        check_project(result, generated=True, strict_evidence=True)

    def test_reports_and_human_output_are_detached_complete_and_control_safe(self):
        tracker = rich(self.root)
        request = withdrawal(tracker, consent=False)
        request['planning']['reason'] = 'line one\nline two\x1b[31m\u202e' + 'very long ' * 300
        original = deepcopy(request); files = managed(self.root)
        _, report = transfer_tasks(self.root, request, dry_run=True)
        captured = deepcopy(report)
        text = human_transfer(report)
        self.assertEqual(report, captured)
        self.assertNotIn('\x1b', text)
        self.assertNotIn('\u202e', text)
        self.assertIn('\\u001b[31m\\u202e', text)
        self.assertIn('very long ' * 299, text)
        self.assertIn('Exact catalogue diff:', text)
        self.assertIn('Missing explicit actions:', text)
        report['request']['planning']['targets'].clear()
        report['action_context']['reopen'].clear()
        self.assertEqual(request, original)
        self.assertEqual(managed(self.root), files)
        self.assertIsNotNone(tracker.state['current'])

    def test_custom_paths_use_one_outer_intent_and_no_nested_publications(self):
        tracker = rich(self.root, custom=True)
        with mock.patch('queuetie.disposition_operations.transition_tasks', side_effect=AssertionError('no nested writer')):
            result, _ = transfer_tasks(self.root, withdrawal(tracker))
        self.assertEqual(result.config.names, tracker.config.names)
        self.assertEqual(len(result.state['sequence_transfers']), 1)
        self.assertIsNone(result.state['pending_planning'])
        self.assertIsNone(result.state['pending_transfer'])
        check_project(result, generated=True, strict_evidence=True)


for _before, _after in permutations(('planned', 'unplanned', 'rejected'), 2):
    def bind(before, after):
        def test(self): self.direction(before, after)
        return test
    setattr(TransferCompositionTests, 'test_direction_' + _before + '_to_' + _after, bind(_before, _after))
