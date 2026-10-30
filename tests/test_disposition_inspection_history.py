"""Captured planning evidence and definition-only comparison projections."""
from __future__ import annotations

from copy import deepcopy
import json
from unittest import mock

from queuetie.comparison import compare_catalogues
from queuetie.disposition_inspection import inspection_planning, planning_index
from queuetie.disposition_operations import transition_tasks
from queuetie.lifecycle import restore_task
from queuetie.notes import note_task
from queuetie.operations import add_task, done_task, initialize
from queuetie.removal import remove_tasks
from queuetie.snapshots import capture_project
from queuetie.storage import atomic_write, decode_json
from queuetie.tracker import Tracker
from disposition_storage_support import PAIR, forbid_providers, managed, safe_json, store
from test_deferrals import WaitingCase


class DispositionInspectionHistoryTests(WaitingCase):
    def test_each_retirement_captures_its_own_definition_and_applicable_rationale(self):
        self.setup_tasks()
        note_task(self.root, '01.01', message='Earlier observation')
        done_task(self.root, '01.01', message='Earlier successful cycle')
        before_journal = Tracker(self.root).file_bytes('done')
        _, rejected = transition_tasks(self.root, ['01.01'], 'rejected', reason='First rejection café',
                                        actions={'reopen': ['01.01']})
        remove_tasks(self.root, ['01.01'])
        restore_task(self.root, '01.01')
        _, amended = transition_tasks(self.root, ['01.01'], 'rejected', reason='Amended rationale 雪', amend_reason=True)
        remove_tasks(self.root, ['01.01'])
        restore_task(self.root, '01.01')
        _, reconsidered = transition_tasks(self.root, ['01.01'], 'unplanned', reason='Return to review')
        remove_tasks(self.root, ['01.01'])
        snapshot = Tracker(self.root)
        restore_task(self.root, '01.01')
        transition_tasks(self.root, ['01.01'], 'planned', reason='A later new commitment',
                         placement={'01.01': 'group-only'})
        before = managed(self.root)
        with forbid_providers():
            result = Tracker(self.root).status('01.01', history=True)
            captured = snapshot.status('01.01', history=True)
        removals = [row for row in result['history'] if row['operation'] == 'remove']
        self.assertEqual([row['disposition'] for row in removals], ['rejected', 'rejected', 'unplanned'])
        self.assertEqual([row['metadata']['disposition'] for row in removals], ['rejected', 'rejected', 'unplanned'])
        self.assertEqual([row['planning_decision']['operation_id'] for row in removals],
                         [rejected['event']['operation_id'], amended['event']['operation_id'],
                          reconsidered['event']['operation_id']])
        self.assertEqual([row['planning_decision']['reason'] for row in removals],
                         ['First rejection café', 'Amended rationale 雪', 'Return to review'])
        self.assertEqual(result['disposition'], 'planned')
        self.assertEqual(result['planning_decision']['reason'], 'A later new commitment')
        self.assertEqual(captured['disposition'], 'unplanned')
        self.assertEqual(captured['planning_decision']['reason'], 'Return to review')
        for row in result['history']:
            if row['operation'] != 'remove':
                self.assertNotIn('disposition', row)
        self.assertEqual(Tracker(self.root).file_bytes('done'), before_journal)
        self.assertEqual(managed(self.root), before)

    def test_project_snapshot_carries_old_reason_and_provenance_without_live_reads(self):
        self.setup_tasks()
        _, old = transition_tasks(self.root, ['01.01'], 'rejected', reason='Captured rejection')
        remove_tasks(self.root, ['01.01'])
        captured = capture_project(self.root)
        files = deepcopy(captured.files)
        restore_task(self.root, '01.01')
        transition_tasks(self.root, ['01.01'], 'unplanned', reason='Later reconsideration')
        with forbid_providers(), mock.patch('queuetie.tracker.git_head', side_effect=AssertionError('live HEAD')):
            historical = Tracker(self.root, config=captured.config, policy=captured.policy,
                state=decode_json(captured.files[captured.config.state], 'captured state'),
                catalogue_text=captured.files[captured.config.tasks].decode('utf-8'),
                _head=captured.head, _today=captured.today)
            historical._files = dict(captured.files)
            row = historical.status('01.01', history=True)
        self.assertEqual(row['status'], 'removed')
        self.assertEqual(row['disposition'], 'rejected')
        self.assertEqual(row['planning_decision']['operation_id'], old['event']['operation_id'])
        self.assertEqual(row['planning_decision']['recorded_at'], old['event']['recorded_at'])
        self.assertEqual(row['planning_decision']['provenance'], 'no-git')
        self.assertIsNone(row['planning_decision']['head'])
        self.assertEqual(captured.files, files)

    def test_unrecorded_legacy_rationale_stays_unknown_for_live_and_archived_records(self):
        self.setup_tasks()
        remove_tasks(self.root, ['01.01'])
        restore_task(self.root, '01.01')
        store(self.root, 'rejected')
        tracker = Tracker(self.root)
        before = managed(self.root)
        with forbid_providers():
            row = tracker.status('01.01', history=True)
        self.assertEqual(row['disposition'], 'rejected')
        self.assertIsNone(row['planning_decision'])
        self.assertEqual(row['planning_history'], [])
        previous, = [e for e in row['history'] if e['operation'] == 'remove']
        self.assertEqual(previous['disposition'], 'planned')
        self.assertNotIn('disposition', previous['metadata'])
        self.assertIsNone(previous['planning_decision'])
        self.assertEqual(managed(self.root), before)

    def test_decision_provenance_uses_actual_git_head_and_retains_prior_no_git_record(self):
        self.setup_tasks()
        _, first = transition_tasks(self.root, ['01.01'], 'unplanned', reason='Before Git exists')
        head = self.with_git()
        _, second = transition_tasks(self.root, ['01.01'], 'rejected', reason='A Git-associated decision')
        tracker = Tracker(self.root)
        with forbid_providers():
            row = tracker.status('01.01', history=True)
        self.assertEqual(row['planning_decision']['head'], head)
        self.assertEqual(row['planning_decision']['provenance'], 'git')
        self.assertEqual(row['planning_decision']['operation_id'], second['event']['operation_id'])
        self.assertEqual([e['provenance'] for e in row['planning_history']], ['no-git', 'git'])
        self.assertEqual(row['planning_history'][0]['operation_id'], first['event']['operation_id'])
        self.assertIsNone(row['planning_history'][0]['head'])

    def test_shared_index_is_built_once_and_ordinary_rows_do_not_repeat_batch_receipts(self):
        initialize(self.root)
        ids = [f'01.{index:02}' for index in range(1, 17)]
        for ident in ids:
            add_task(self.root, ident, title='Retained idea ' + ident)
        transition_tasks(self.root, ids, 'unplanned', reason='A shared review decision')
        tracker = Tracker(self.root)
        tracker.__dict__.pop('_planning_inspection_cache', None)
        before = deepcopy(tracker.state)
        with mock.patch('queuetie.disposition_inspection.planning_index', wraps=planning_index) as build:
            rows = [inspection_planning(tracker, ident)['planning_decision'] for ident in ids]
            self.assertEqual(build.call_count, 1)
        for ident, decision in zip(ids, rows):
            self.assertEqual(decision['task'], ident)
            self.assertEqual(decision['scope'], 'task')
            self.assertEqual(decision['change'], {'before': 'planned', 'after': 'unplanned', 'changed': True})
            self.assertNotIn('targets', decision)
            self.assertNotIn('changes', decision)
            self.assertNotIn('source_context', decision)
            self.assertNotIn('actions', decision)
            self.assertEqual(set(decision['cycle_context']), {'completion_count', 'cycles', 'lifecycle_count', 'complete'})
        event, = inspection_planning(tracker, ids[0], history=True)['planning_history']
        self.assertEqual(event['scope'], 'event')
        self.assertEqual(event['targets'], ids)
        self.assertEqual(set(event['changes']), set(ids))
        rows[0]['change']['after'] = 'rejected'
        event['source_context']['postconditions'][ids[0]]['complete'] = True
        detached_index = planning_index(tracker.state)
        detached_index.latest[ids[0]]['reason'] = 'Caller mutation'
        self.assertEqual(tracker.state, before)
        self.assertEqual(inspection_planning(tracker, ids[0])['planning_decision']['reason'], 'A shared review decision')

    def test_cached_decisions_follow_snapshot_append_and_replacement(self):
        self.setup_tasks()
        transition_tasks(self.root, ['01.01'], 'unplanned', reason='Initial review')
        original = Tracker(self.root)
        before = deepcopy(original.state)
        transition_tasks(self.root, ['01.01'], 'rejected', reason='Later decision')
        later = deepcopy(Tracker(self.root).state['planning_events'][-1])
        for change in ('append', 'list', 'state', 'last'):
            with self.subTest(change=change):
                tracker = Tracker(self.root)
                tracker.state = deepcopy(before)
                if change == 'last':
                    tracker.state['planning_events'].append(deepcopy(later))
                initial = inspection_planning(tracker, '01.01', history=True)
                updated = deepcopy(later)
                updated['reason'] = 'Replacement ' + change
                if change == 'append':
                    tracker.state['planning_events'].append(updated)
                elif change == 'list':
                    tracker.state['planning_events'] = [updated]
                elif change == 'state':
                    tracker.state = {**tracker.state, 'planning_events': [updated]}
                else:
                    tracker.state['planning_events'][-1] = updated
                result = inspection_planning(tracker, '01.01', history=True)
                self.assertEqual(result['planning_decision']['reason'], updated['reason'])
                self.assertEqual(result['planning_history'][-1]['reason'], updated['reason'])
                result['planning_decision']['change']['after'] = 'planned'
                result['planning_history'][-1]['changes']['01.01']['after'] = 'planned'
                self.assertEqual(inspection_planning(tracker, '01.01')['planning_decision']['change']['after'],
                                 'rejected')
                self.assertEqual(initial['planning_decision']['reason'],
                                 'Later decision' if change == 'last' else 'Initial review')
        self.assertEqual(original.state, before)
        self.assertEqual(inspection_planning(original, '01.01')['planning_decision']['reason'], 'Initial review')

    def test_comparison_exposes_all_changed_definitions_without_importing_incoming_history(self):
        self.setup_tasks()
        add_task(self.root, '01.03', title='Only local')
        _, decision = transition_tasks(self.root, ['01.01'], 'rejected', reason='Local reason is not imported')
        incoming_root = self.root / 'incoming-project'
        initialize(incoming_root)
        add_task(incoming_root, '01.01', title='Changed title')
        store(incoming_root, 'unplanned')
        add_task(incoming_root, '01.02', title='Second', description='Second acceptance criteria.')
        done_task(incoming_root, '01.02', message='Different project evidence must not be read')
        add_task(incoming_root, '01.04', title='Only incoming', model_override=deepcopy(PAIR))
        store(incoming_root, 'unplanned', ident='01.04')
        (incoming_root / 'task-state.json').write_text('{not readable state')
        (incoming_root / 'DONE.md').write_text('Invalid journal \0 data')
        before = self.files()
        with forbid_providers():
            result = compare_catalogues(Tracker(self.root), incoming_root / 'TASKS.md')
        self.assertEqual(result['only_local'], ['01.03'])
        self.assertEqual(result['only_incoming'], ['01.04'])
        self.assertEqual(result['state_changes'], [{'task': '01.02', 'local_complete': False, 'incoming_complete': True}])
        self.assertEqual(result['disposition_changes'], [{'task': '01.01', 'local_disposition': 'rejected',
                         'incoming_disposition': 'unplanned', 'local_complete': False, 'incoming_complete': False}])
        self.assertEqual([row['task'] for row in result['item_changes']], ['01.01', '01.02', '01.03', '01.04'])
        rows = {row['task']: row for row in result['item_changes']}
        self.assertIsNone(rows['01.03']['incoming'])
        self.assertIsNone(rows['01.04']['local'])
        self.assertEqual(rows['01.04']['incoming']['metadata']['model_override'], PAIR)
        self.assertEqual(rows['01.02']['incoming']['disposition'], 'planned')
        for row in rows.values():
            self.assertEqual(row['comparison_basis'], 'catalogue-definitions')
            self.assertIs(row['decision_history_compared'], False)
            for side in ('local', 'incoming'):
                if row[side] is not None:
                    self.assertNotIn('planning_decision', row[side])
                    self.assertNotIn('recorded_at', row[side])
        self.assertNotIn(decision['event']['operation_id'], json.dumps(result))
        self.assertEqual(result['disposition_count_changes'], [{
            'local': {'planned': 2, 'unplanned': 0, 'rejected': 1},
            'incoming': {'planned': 1, 'unplanned': 2, 'rejected': 0}}])
        original = deepcopy(result)
        rows['01.04']['incoming']['metadata']['model_override']['spec'] = 'Mutated caller copy'
        result['disposition_count_changes'][0]['local']['rejected'] = 100
        self.assertEqual(compare_catalogues(Tracker(self.root), incoming_root / 'TASKS.md'), original)
        self.assertEqual(self.files(), before)

    def test_equal_counts_do_not_hide_swapped_dispositions_and_equal_catalogues_stay_empty(self):
        self.setup_tasks()
        transition_tasks(self.root, ['01.01'], 'unplanned', reason='Review first')
        transition_tasks(self.root, ['01.02'], 'rejected', reason='Reject second')
        tracker = Tracker(self.root)
        text = tracker.catalogue_text
        for ident, value in (('01.02', 'unplanned'), ('01.01', 'rejected')):
            task = tracker.tasks[ident]
            metadata = {**task.metadata, 'disposition': value}
            text = text[:task.metadata_start] + safe_json(metadata) + text[task.metadata_end:]
        incoming = self.root / 'incoming.md'
        atomic_write(incoming, text)
        with forbid_providers():
            result = compare_catalogues(tracker, incoming)
            same = compare_catalogues(tracker, tracker.config.tasks)
        self.assertEqual(len(result['disposition_changes']), 2)
        self.assertEqual(len(result['item_changes']), 2)
        self.assertEqual(result['disposition_count_changes'], [])
        self.assertFalse(any(same.values()))
