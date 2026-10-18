"""27.04: rejected decisions through edits, archives, comparisons and recovery.

Rejection is a retained planning decision, not completion evidence. Ordinary
metadata edits, notes, removal and restore keep it with every earlier reason;
comparisons and snapshots tell disposition changes apart from completion or
prose; reopening an earlier execution cycle never reverses it; and damaged or
mismatched decision receipts are refused without publication.
"""
from copy import deepcopy
import json
from pathlib import Path
import shutil
import tempfile
from unittest import mock

from queuetie.commitments import disposition_tasks
from queuetie.comparison import compare_catalogues
from queuetie.errors import TaskError
from queuetie.lifecycle import reopen_task, restore_task
from queuetie.notes import note_task
from queuetie.operations import initialize, add_task, edit_task, done_task, change_state
from queuetie.removal import remove_tasks, _span
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker
from queuetie.validation import check_project
from queuetie.views import render_views
from unplanned_lifecycle_support import (
    UnplannedLifecycleCase, create, retained, managed, forbid_providers, PAIR, IDENT, ALIAS,
)

REASON = 'Reopened scope awaits explicit review'


def rejected(root, **kwargs):
    return create(root, disposition='rejected', **kwargs)


class RejectedLifecycleTests(UnplannedLifecycleCase):
    def assert_rejected(self, tracker, ident=IDENT, reason=REASON):
        row = tracker.status(ident)
        self.assertEqual(row['disposition'], 'rejected')
        self.assertFalse(row['selectable'])
        self.assertFalse(row['complete'])
        self.assertEqual(row['delivery_membership'], dict(group_gates=[], sequence=None))
        self.assertNotIn(ident, [i for r in tracker.plan()['forecast'] for i in r['tasks']])
        self.assertNotIn(ident, [r['task'] for r in tracker.review(limit=None)['items']])
        live = [r['task'] for r in tracker.rejected(limit=None)['items']]
        self.assertEqual(ident in live, ident in tracker.tasks)
        if reason is not None:
            self.assertEqual(row['planning_decision']['reason'], reason)

    def refused(self, action):
        before = managed(self.root)
        with self.assertRaises(TaskError) as caught:
            action()
        self.assertEqual(managed(self.root), before)
        return caught.exception

    def test_ordinary_metadata_edits_and_notes_keep_the_exact_rejection(self):
        with forbid_providers():
            original = rejected(self.root, custom=True, crlf=True)
            evidence = retained(original)
            for changes in (dict(description='Edited declined scope café.\n'), dict(labels=['kept']),
                            dict(model_override={'provider': 'missing', 'spec': '  ${RAW}\n雪  '}),
                            dict(model_override=None), dict(model_override=PAIR), dict(priority=1),
                            dict(parent='02.01'), dict(title='Retitled, still declined')):
                with self.subTest(changes=changes):
                    edit_task(self.root, ALIAS, changes=changes)
                    tracker = self.strict()
                    self.assert_rejected(tracker)
                    self.assertEqual(retained(tracker), evidence)
                    self.assertNotIn(b'\n', tracker.file_bytes('tasks').replace(b'\r\n', b''))
                    self.assertEqual(tracker.config.tasks.stat().st_mode & 0o777, 0o640)
            note_task(self.root, ALIAS, message='Observation, not reconsideration.', request_id='later-note')
            self.assert_rejected(self.strict())
            self.refused(lambda: edit_task(self.root, ALIAS, changes={'disposition': 'unplanned'}))
            self.refused(lambda: edit_task(self.root, ALIAS, also=['02.01'], changes={'disposition': 'planned'}))
            edit_task(self.root, ALIAS, also=['02.01'], changes={'labels': ['batch']})
            tracker = self.strict()
            self.assert_rejected(tracker)
            self.assertEqual(tracker.tasks['02.01'].disposition, 'planned')

    def test_remove_restore_cycles_keep_rejection_reasons_modes_and_identity(self):
        with forbid_providers():
            initial = rejected(self.root, custom=True, crlf=True)
            evidence = retained(initial)
            start, end = _span(initial, IDENT)
            block = initial.catalogue_text[start:end]
            decision = initial.status(ALIAS)['planning_decision']['operation_id']
            for cycle in range(2):
                with self.subTest(cycle=cycle):
                    removed, _ = remove_tasks(self.root, [ALIAS])
                    self.assert_rejected(removed)
                    self.assertEqual(removed.rejected(limit=None)['items'], [])
                    self.assertEqual(removed.status(ALIAS)['planning_decision']['operation_id'], decision)
                    self.assertEqual(removed.state['removed'][IDENT]['block'], block)
                    restored, _ = restore_task(self.root, ALIAS, reason='Restore the declined identity')
                    self.assertEqual(restored.catalogue_text, initial.catalogue_text)
                    self.assert_rejected(restored)
                    self.assertEqual(retained(restored), evidence)
                    self.assertEqual(restored.config.tasks.stat().st_mode & 0o777, 0o640)
                    self.assertEqual(restored.config.state.stat().st_mode & 0o777, 0o600)
                    self.strict()
            captures = [e for e in Tracker(self.root).status(ALIAS, history=True)['history']
                        if e['operation'] == 'remove']
            self.assertTrue(all(e['disposition'] == 'rejected' and e['archived_definition'] == block and
                                e['planning_decision']['reason'] == REASON for e in captures))
        remove_tasks(self.root, [ALIAS])
        for action in (lambda: add_task(self.root, '03.01', title='Collision', aliases=[ALIAS]),
                       lambda: add_task(self.root, IDENT, title='Reused declined ID'),
                       lambda: add_task(self.root, IDENT, title='Reused', disposition='rejected', reason='Again'),
                       lambda: disposition_tasks(self.root, [IDENT], 'planned', reason='Revive', group_only=True)):
            self.refused(action)

    def test_restore_never_plans_and_each_archive_keeps_its_own_reason(self):
        initial = rejected(self.root)
        add_task(self.root, 'G01.1', title='Gate over planned scope')
        remove_tasks(self.root, [ALIAS])
        done_task(self.root, 'G01.1', message='Checked the current planned scope.')
        restore_task(self.root, ALIAS)
        tracker = self.strict()
        self.assert_rejected(tracker)
        self.assertNotIn(IDENT, tracker.edges['G01.1'])
        self.assertIn('G01.1', tracker.done)
        disposition_tasks(self.root, [ALIAS], 'rejected', reason='Clarified rejection', amend_reason=True)
        remove_tasks(self.root, [ALIAS])
        restore_task(self.root, ALIAS)
        history = self.strict().status(ALIAS, history=True)
        captures = [e for e in history['history'] if e['operation'] == 'remove']
        self.assertEqual([e['planning_decision']['reason'] for e in captures], [REASON, 'Clarified rejection'])
        row, = Tracker(self.root).rejected()['items']
        self.assertEqual(row['rejection']['reason'], 'Clarified rejection')
        self.assertEqual(row['rejection']['times_rejected'], 1)
        self.assertEqual(Tracker(self.root).state['completions'][IDENT], initial.state['completions'][IDENT])

    def test_completed_then_rejected_keeps_success_and_reopen_cannot_reverse_the_decision(self):
        initial = rejected(self.root)
        original = retained(initial)
        self.assertEqual(len(original['completions'][IDENT]), 1)
        self.assertIn(b'Actual success in the earlier execution cycle.', original['journal'])
        decision = initial.state['planning_events'][-1]
        self.assertEqual(decision['changes'][IDENT], dict(before='planned', after='rejected', changed=True))
        self.assertFalse(decision['completion_evidence'])
        self.assertEqual(decision['actions']['requested']['reopen'], [IDENT])
        with forbid_providers():
            for action in (lambda: done_task(self.root, ALIAS, message='Actual success in the earlier execution cycle.'),
                           lambda: done_task(self.root, ALIAS, no_message=True),
                           lambda: done_task(self.root, ALIAS, message='New off-plan success'),
                           lambda: change_state(self.root, 'select', ident=IDENT, reason='Work on it'),
                           lambda: change_state(self.root, 'defer', ident=IDENT, reason='Hold it')):
                self.refused(action)
            before = managed(self.root)
            try:
                reopen_task(self.root, ALIAS, reason='Recheck the earlier execution cycle')
            except TaskError:
                pass
            self.assertEqual(managed(self.root), before)
            tracker = self.strict()
            self.assert_rejected(tracker)
            self.assertEqual(retained(tracker), original)
            history = tracker.status(ALIAS, history=True)
            self.assertEqual(sum(e['operation'] == 'done' for e in history['history']), 1)
            self.assertTrue(all(e['completion_evidence'] is False for e in history['planning_history']))

    def test_rejecting_completed_work_requires_explicit_reopen_and_keeps_the_journal(self):
        initialize(self.root)
        add_task(self.root, '05.01', title='Shipped feature', aliases=['shipped'])
        done_task(self.root, 'shipped', message='Delivered in the first cycle.')
        initial = Tracker(self.root)
        self.refused(lambda: disposition_tasks(self.root, ['shipped'], 'rejected', reason='Withdrawn'))
        preview = disposition_tasks(self.root, ['shipped'], 'rejected', reason='Withdrawn', dry_run=True)[1]
        self.assertFalse(preview['can_apply'])
        self.assertIn('05.01', preview['missing_actions']['reopen'])
        disposition_tasks(self.root, ['shipped'], 'rejected', reason='Withdrawn', actions={'reopen': ['05.01']})
        tracker = self.strict()
        self.assert_rejected(tracker, '05.01', 'Withdrawn')
        self.assertEqual(tracker.file_bytes('done'), initial.file_bytes('done'))
        self.assertEqual(tracker.state['completions'], initial.state['completions'])
        reopen = [e for e in tracker.state['lifecycle'] if e['operation'] == 'reopen']
        self.assertEqual(len(reopen), 1)
        self.assertEqual(reopen[0]['operation_id'], tracker.state['planning_events'][-1]['source_context']['correction_id'])


class RejectedInterchangeTests(UnplannedLifecycleCase):
    def test_catalogue_only_adoption_keeps_rejection_but_has_unknown_history(self):
        source = rejected(self.root, custom=True, crlf=True)
        with tempfile.TemporaryDirectory() as directory, forbid_providers():
            target = Path(directory)
            path = target / 'TASKS.md'
            path.write_bytes(source.file_bytes('tasks'))
            path.chmod(0o640)
            initialize(target)
            imported = Tracker(target)
            self.assertEqual(imported.file_bytes('tasks'), source.file_bytes('tasks'))
            self.assertEqual(imported.status(ALIAS)['disposition'], 'rejected')
            self.assertFalse(imported.status(ALIAS)['selectable'])
            # No decision, reason or completion is invented for the adopted definition.
            self.assertIsNone(imported.status(ALIAS)['planning_decision'])
            self.assertFalse(imported.state.get('planning_events'))
            self.assertFalse(imported.state.get('completions'))
            row, = imported.rejected()['items']
            self.assertEqual((row['rejection']['reason'], row['rejection']['times_rejected'], row['decision_history']),
                             (None, 0, []))
            self.assertEqual(imported.config.tasks.stat().st_mode & 0o777, 0o640)

    def test_complete_custom_path_clone_and_archive_restore_in_the_clone_only(self):
        source = rejected(self.root, custom=True, crlf=True, views=True)
        remove_tasks(self.root, [ALIAS])
        source = Tracker(self.root)
        with tempfile.TemporaryDirectory() as directory, forbid_providers():
            target = Path(directory)
            for path in source.config.managed_paths():
                if path.exists():
                    dest = target / path.relative_to(source.config.root)
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(path, dest)
            before = managed(target)
            initialize(target)
            self.assertEqual(managed(target), before)
            cloned = Tracker(target)
            self.assertEqual(cloned.state, source.state)
            self.assertEqual(cloned.status(ALIAS, history=True), source.status(ALIAS, history=True))
            restore_task(target, ALIAS)
            restored = self.strict(target)
            self.assertEqual(restored.status(ALIAS)['disposition'], 'rejected')
            self.assertEqual([r['task'] for r in restored.rejected()['items']], [IDENT])
            self.assertEqual(restored.config.tasks.stat().st_mode & 0o777, 0o640)
        self.assertNotIn(IDENT, Tracker(self.root).tasks)
        self.assertEqual(Tracker(self.root).state, source.state)

    def test_held_and_archived_snapshots_do_not_project_later_reconsideration(self):
        captured = rejected(self.root, custom=True, views=True)
        history = captured.status(ALIAS, history=True)
        views = render_views(captured, captured._files)
        register = captured.rejected(limit=None)
        remove_tasks(self.root, [ALIAS])
        archived = Tracker(self.root)
        archived_history = archived.status(ALIAS, history=True)
        restore_task(self.root, ALIAS)
        disposition_tasks(self.root, [ALIAS], 'unplanned', reason='Later reconsideration')
        disposition_tasks(self.root, [ALIAS], 'planned', reason='Later commitment', group_only=True)
        before = managed(self.root)
        with forbid_providers(), mock.patch.object(Path, 'read_bytes', side_effect=AssertionError('live file read')):
            self.assertEqual(captured.status(ALIAS, history=True), history)
            self.assertEqual(render_views(captured, captured._files), views)
            self.assertEqual(captured.rejected(limit=None), register)
            self.assertEqual(archived.status(ALIAS, history=True), archived_history)
            self.assertEqual((archived_history['status'], archived_history['disposition']), ('removed', 'rejected'))
        self.assertEqual(managed(self.root), before)
        self.assertEqual(Tracker(self.root).tasks[IDENT].disposition, 'planned')

    def test_compare_separates_disposition_changes_from_completion_and_prose(self):
        initialize(self.root)
        add_task(self.root, '05.01', title='Shipped feature', aliases=['shipped'])
        add_task(self.root, '05.02', title='Prose changed')
        add_task(self.root, '05.03', title='Completed only')
        done_task(self.root, 'shipped', message='Delivered in the first cycle.')
        incoming = self.root / 'incoming.md'
        incoming.write_bytes(Tracker(self.root).file_bytes('tasks'))
        disposition_tasks(self.root, ['shipped'], 'rejected', reason='Withdrawn', actions={'reopen': ['05.01']})
        edit_task(self.root, '05.02', changes={'description': 'Local prose only'})
        done_task(self.root, '05.03', message='Completed locally')
        before = managed(self.root)
        with forbid_providers():
            result = compare_catalogues(Tracker(self.root), incoming)
        self.assertEqual(result['disposition_changes'], [dict(task='05.01', local_disposition='rejected',
            incoming_disposition='planned', local_complete=False, incoming_complete=True)])
        self.assertEqual(result['definition_changes'], ['05.02'])
        self.assertEqual({r['task'] for r in result['state_changes']}, {'05.01', '05.03'})
        self.assertNotIn('05.03', [r['task'] for r in result['disposition_changes']])
        self.assertEqual(managed(self.root), before)


class RejectedCorruptionTests(UnplannedLifecycleCase):
    def corrupt(self, tracker, mutate):
        state = json.loads(tracker.config.state.read_text())
        mutate(state)
        atomic_write(tracker.config.state, json.dumps(state, ensure_ascii=False))

    def test_current_rejection_and_retained_history_must_agree(self):
        for mutation in ('after', 'drop', 'before', 'catalogue'):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as d:
                root = Path(d)
                tracker = rejected(root, completed_history=False)
                if mutation == 'after':
                    self.corrupt(tracker, lambda s: s['planning_events'][-1]['changes'][IDENT].update(after='unplanned'))
                elif mutation == 'drop':
                    self.corrupt(tracker, lambda s: s.update(planning_events=[]))
                elif mutation == 'before':
                    self.corrupt(tracker, lambda s: s['planning_events'][-1]['changes'][IDENT].update(before='planned'))
                else:
                    atomic_write(tracker.config.tasks,
                                 tracker.catalogue_text.replace('"rejected"', '"unplanned"'))
                before = managed(root)
                with self.assertRaises(TaskError):
                    check_project(Tracker(root), generated=True, strict_evidence=True)
                self.assertEqual(managed(root), before)

    def test_archived_rejection_must_match_its_retained_decision(self):
        tracker = rejected(self.root)
        remove_tasks(self.root, [ALIAS])
        tracker = Tracker(self.root)
        block = tracker.state['removed'][IDENT]['block']
        self.corrupt(tracker, lambda s: s['removed'][IDENT].update(block=block.replace('"rejected"', '"unplanned"')))
        before = managed(self.root)
        with self.assertRaises(TaskError):
            check_project(Tracker(self.root), generated=True, strict_evidence=True)
        with self.assertRaises(TaskError):
            restore_task(self.root, ALIAS)
        self.assertEqual(managed(self.root), before)
