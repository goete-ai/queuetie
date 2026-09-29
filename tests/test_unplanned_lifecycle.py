"""26.04 edits, execution cycles, retirement and dormant eligibility records."""
from copy import deepcopy
import json
from pathlib import Path
from unittest import mock

from disposition_storage_support import store
from queuetie.commitments import disposition_tasks
from queuetie.errors import TaskError
from queuetie.lifecycle import reopen_task, restore_task
from queuetie.notes import note_task
from queuetie.operations import initialize, add_task, edit_task, done_task, change_state
from queuetie.removal import remove_tasks, _span
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker
from unplanned_lifecycle_support import (
    UnplannedLifecycleCase, create, retained, managed, forbid_providers, PAIR, IDENT, ALIAS,
)


class UnplannedLifecycleTests(UnplannedLifecycleCase):
    def test_description_model_label_parent_and_priority_edits_keep_exact_decisions(self):
        with forbid_providers():
            original = create(self.root, custom=True, crlf=True)
            evidence = retained(original)
            independent = original.tasks['02.01'].body
            edits = [dict(description='Edited scope café.  \n\nStill review.'),
                     dict(model_override={'provider': 'missing', 'spec': '  ${RAW}\n雪  '}),
                     dict(model_override=None), dict(model_override=PAIR),
                     dict(labels=['kept', 'review']), dict(priority=1),
                     dict(parent='02.01'), dict(title='Reviewed title, not committed')]
            for changes in edits:
                with self.subTest(changes=changes):
                    edit_task(self.root, ALIAS, changes=changes)
                    tracker = self.strict()
                    self.assert_review_only(tracker)
                    self.assertEqual(retained(tracker), evidence)
                    self.assertEqual(tracker.tasks['02.01'].body, independent)
                    self.assertEqual(tracker.tasks[IDENT].metadata['aliases'], [ALIAS, 'literal-id'])
                    self.assertEqual(tracker.resolve_id(ALIAS), IDENT)
                    self.assertNotIn(b'\n', tracker.file_bytes('tasks').replace(b'\r\n', b''))
                    self.assertEqual(tracker.config.tasks.stat().st_mode & 0o777, 0o640)

    def test_note_file_preview_and_exact_retry_never_change_commitment_or_success(self):
        with forbid_providers():
            initial = create(self.root)
            evidence = retained(initial)
            path = self.root / 'note-input.md'
            path.write_text('Further research café\n', encoding='utf-8')
            before = managed(self.root)
            note_task(self.root, ALIAS, message_file=path, request_id='extra-observation', dry_run=True)
            self.assertEqual(managed(self.root), before)
            note_task(self.root, ALIAS, message_file=path, request_id='extra-observation')
            before = managed(self.root)
            note_task(self.root, ALIAS, message_file=path, request_id='extra-observation')
            self.assertEqual(managed(self.root), before)
            current = self.strict()
            self.assert_review_only(current)
            after = retained(current)
            self.assertEqual(after.pop('notes')[:len(evidence['notes'])], evidence.pop('notes'))
            self.assertEqual(after, evidence)
            self.assertFalse(current.state['notes'][-1]['complete'])

    def test_retire_restore_repeated_cycles_preserve_source_modes_and_provenance(self):
        with forbid_providers():
            initial = create(self.root, custom=True, crlf=True)
            evidence = retained(initial)
            start, end = _span(initial, IDENT)
            block = initial.catalogue_text[start:end]
            for cycle in range(3):
                with self.subTest(cycle=cycle):
                    removed, _ = remove_tasks(self.root, [ALIAS])
                    self.assert_review_only(removed)
                    self.assertEqual(removed.state['removed'][IDENT]['block'], block)
                    self.assertEqual(removed.status(ALIAS)['planning_decision']['operation_id'],
                                     initial.status(ALIAS)['planning_decision']['operation_id'])
                    restored, _ = restore_task(self.root, ALIAS, reason='Restore the same review identity')
                    self.assertEqual(restored.catalogue_text, initial.catalogue_text)
                    self.assertEqual(retained(Tracker(self.root)), evidence)
                    self.assert_review_only(restored)
                    self.assertEqual(restored.config.tasks.stat().st_mode & 0o777, 0o640)
                    self.assertEqual(restored.config.state.stat().st_mode & 0o777, 0o600)
                    self.strict()
            captures = [e for e in Tracker(self.root).status(ALIAS, history=True)['history']
                        if e['operation'] == 'remove']
            self.assertEqual(len(captures), 3)
            self.assertTrue(all(e['disposition'] == 'unplanned' and e['archived_definition'] == block for e in captures))

    def test_restore_under_explicitly_closed_gate_stays_outside_its_obligations(self):
        create(self.root)
        remove_tasks(self.root, [ALIAS])
        add_task(self.root, 'G01.1', title='Gate over planned scope')
        done_task(self.root, 'G01.1', message='Explicitly checked the current planned scope.')
        before = retained(Tracker(self.root))
        with forbid_providers():
            restore_task(self.root, ALIAS)
            tracker = self.strict()
            self.assert_review_only(tracker)
        self.assertIn('G01.1', tracker.done)
        self.assertNotIn(IDENT, tracker.edges['G01.1'])
        self.assertEqual(retained(tracker), before)
        preview = disposition_tasks(self.root, [ALIAS], 'planned', group_only=True,
                                    reason='New commitment needs explicit gate correction', dry_run=True)[1]
        self.assertFalse(preview['can_apply'])
        self.assertIn('G01.1', preview['missing_actions']['reopen'])

    def test_done_reconciliation_and_new_cycle_are_distinct_from_review_decision(self):
        initial = create(self.root)
        original = retained(initial)
        with forbid_providers():
            for kwargs in (dict(message='Actual success in the earlier execution cycle.'),
                           dict(no_message=True), dict(message='New off-plan success', dry_run=True)):
                before = managed(self.root)
                with self.assertRaises(TaskError):
                    done_task(self.root, ALIAS, **kwargs)
                self.assertEqual(managed(self.root), before)
            disposition_tasks(self.root, [ALIAS], 'planned', reason='Explicit new delivery scope', group_only=True)
            done_task(self.root, ALIAS, message='Measured new cycle, not inferred from the earlier one.')
            tracker = self.strict()
            self.assertEqual(len(tracker.state['completions'][IDENT]), 2)
            self.assertEqual(tracker.state['completions'][IDENT][0], original['completions'][IDENT][0])
            self.assertTrue(tracker.file_bytes('done').startswith(original['journal'].split(b'## ')[0]))
            history = tracker.status(ALIAS, history=True)
            self.assertEqual(sum(e['operation'] == 'done' for e in history['history']), 2)
            self.assertTrue(all(e['completion_evidence'] is False for e in history['planning_history']))
            self.assertEqual(history['planning_history'][0]['operation_id'], original['decisions'][0]['operation_id'])

    def test_imported_completed_unplanned_record_reopens_without_becoming_planned(self):
        initialize(self.root)
        add_task(self.root, IDENT, title='Legacy success', aliases=[ALIAS])
        done_task(self.root, ALIAS, message='Legacy evidence remains a success record.')
        store(self.root, 'unplanned', ident=IDENT)  # Older source has no planning log.
        change_state(self.root, 'sync')
        initial = Tracker(self.root)
        before = managed(self.root)
        with self.assertRaises(TaskError):
            done_task(self.root, ALIAS, message='Legacy evidence remains a success record.')
        self.assertEqual(managed(self.root), before)
        with forbid_providers():
            reopen_task(self.root, ALIAS, reason='Recheck the old execution cycle')
            tracker = self.strict()
            self.assert_review_only(tracker)
            self.assertFalse(tracker.tasks[IDENT].done)
            self.assertEqual(tracker.file_bytes('done'), initial.file_bytes('done'))
            self.assertEqual(tracker.state['completions'], initial.state['completions'])
            self.assertFalse(tracker.state.get('planning_events'))
            before = managed(self.root)
            reopen_task(self.root, ALIAS, reason='Recheck the old execution cycle')
            self.assertEqual(managed(self.root), before)

    def test_dormant_selection_and_expired_wait_survive_reads_but_not_restore(self):
        initialize(self.root)
        add_task(self.root, IDENT, title='Imported review', aliases=[ALIAS])
        change_state(self.root, 'select', ident=IDENT, reason='Historical selection')
        change_state(self.root, 'select', clear=True)
        change_state(self.root, 'defer', ident=IDENT, until='2000-01-01', reason='Old wait')
        tracker = Tracker(self.root)
        state = deepcopy(tracker.state)
        state['current'] = deepcopy(state['selections'][-1])
        atomic_write(tracker.config.state, json.dumps(state))
        store(self.root, 'unplanned', ident=IDENT)
        change_state(self.root, 'sync')
        initial = Tracker(self.root)
        self.assertIsNotNone(initial.state['current'])
        self.assertIsNone(initial.active())
        self.assert_review_only(initial)
        self.assertEqual(initial.deferral(IDENT)['state'], 'reconsider now')
        before = managed(self.root)
        with forbid_providers():
            initial.status(ALIAS, history=True)
            initial.review()
            initial.plan()
        self.assertEqual(managed(self.root), before)
        old_wait = deepcopy(initial.state['deferrals'][IDENT])
        old_events = deepcopy(initial.state['deferral_events'])
        removed, _ = remove_tasks(self.root, [ALIAS])
        self.assertEqual(removed.state['removed'][IDENT]['deferral'], old_wait)
        self.assertIsNone(removed.state['current'])
        restored, _ = restore_task(self.root, ALIAS)
        self.assertIsNone(restored.state['current'])
        self.assertNotIn(IDENT, restored.state['deferrals'])
        self.assertEqual(restored.state['selections'], initial.state['selections'])
        self.assertEqual(restored.state['deferral_events'], old_events)
        self.assert_review_only(restored)
        self.assertEqual(self.strict().status(ALIAS, history=True)['history'][-2]['archived_deferral'], old_wait)

    def test_independent_active_selection_and_hold_are_never_cleared_by_retirement(self):
        create(self.root)
        add_task(self.root, '02.02', title='Independent held task')
        change_state(self.root, 'select', ident='02.01', reason='Keep independent work active')
        change_state(self.root, 'defer', ident='02.02', reason='Independent manual hold')
        initial = Tracker(self.root)
        with forbid_providers():
            remove_tasks(self.root, [ALIAS])
            restore_task(self.root, ALIAS)
        tracker = self.strict()
        self.assertEqual(tracker.state['current'], initial.state['current'])
        self.assertEqual(tracker.state['deferrals'], initial.state['deferrals'])
        self.assertEqual(retained(tracker), retained(initial))

    def test_retired_aliases_remain_reserved_and_restore_retry_cannot_overwrite_edits(self):
        create(self.root)
        remove_tasks(self.root, [ALIAS])
        for action in (lambda: add_task(self.root, '03.01', title='Collision', aliases=[ALIAS]),
                       lambda: edit_task(self.root, '02.01', changes={'aliases': ['literal-id']}),
                       lambda: add_task(self.root, IDENT, title='Reused literal ID')):
            before = managed(self.root)
            with self.assertRaises(TaskError):
                action()
            self.assertEqual(managed(self.root), before)
        restore_task(self.root, ALIAS, reason='Reconsider archived review')
        edit_task(self.root, ALIAS, changes={'title': 'Independent later title'})
        before = managed(self.root)
        tracker, report = restore_task(self.root, ALIAS, reason='Reconsider archived review')
        self.assertTrue(report['already_applied'])
        self.assertEqual(managed(self.root), before)
        self.assert_review_only(tracker)
        self.assertEqual(tracker.tasks[IDENT].title, 'Independent later title')

    def test_each_removal_keeps_its_own_decision_reason_not_the_latest_amendment(self):
        initial = create(self.root)
        first = initial.status(ALIAS)['planning_decision']
        remove_tasks(self.root, [ALIAS])
        restore_task(self.root, ALIAS)
        disposition_tasks(self.root, [ALIAS], 'unplanned', reason='Amended review rationale', amend_reason=True)
        remove_tasks(self.root, [ALIAS])
        restore_task(self.root, ALIAS)
        history = self.strict().status(ALIAS, history=True)
        captures = [e for e in history['history'] if e['operation'] == 'remove']
        self.assertEqual([e['planning_decision']['reason'] for e in captures],
                         [first['reason'], 'Amended review rationale'])
        self.assertNotEqual(captures[0]['planning_decision']['operation_id'],
                            captures[1]['planning_decision']['operation_id'])
        self.assertEqual([e['disposition'] for e in captures], ['unplanned', 'unplanned'])

    def test_parent_retirement_requires_explicit_whole_set_and_ordered_restoration(self):
        create(self.root)
        add_task(self.root, '01.004', title='Unplanned child', parent=IDENT, disposition='unplanned', aliases=['child'])
        before = managed(self.root)
        with self.assertRaises(TaskError):
            remove_tasks(self.root, [ALIAS])
        self.assertEqual(managed(self.root), before)
        remove_tasks(self.root, ['child', ALIAS])
        before = managed(self.root)
        with self.assertRaises(TaskError):
            restore_task(self.root, 'child')
        self.assertEqual(managed(self.root), before)
        restore_task(self.root, ALIAS)
        restore_task(self.root, 'child')
        tracker = self.strict()
        self.assert_review_only(tracker)
        self.assert_review_only(tracker, '01.004')
        self.assertEqual(tracker.tasks['01.004'].parent, IDENT)

    def test_mixed_batch_edit_preserves_each_disposition_and_rejects_hidden_transition(self):
        initial = create(self.root)
        with forbid_providers():
            edit_task(self.root, ALIAS, also=['02.01'], changes={'labels': ['batch'], 'description': 'Shared revised scope'})
        tracker = self.strict()
        self.assert_review_only(tracker)
        self.assertEqual(tracker.tasks['02.01'].disposition, 'planned')
        self.assertEqual(retained(tracker), retained(initial))
        before = managed(self.root)
        with self.assertRaises(TaskError):
            edit_task(self.root, ALIAS, changes={'disposition': 'planned'})
        self.assertEqual(managed(self.root), before)
