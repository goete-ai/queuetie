"""24.03 regression cases from independent transition-publication review."""
from __future__ import annotations

import json
from unittest import mock

from queuetie.disposition_operations import DispositionRevision, transition_tasks
from queuetie.errors import TaskError
from queuetie.lifecycle import reopen_task
from queuetie.operations import add_task, change_state, done_task, edit_task, initialize
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker
from queuetie.validation import check_project
from disposition_storage_support import managed
from test_product import ProductCase


class DispositionReviewTests(ProductCase):
    def assert_stale(self, call):
        before = managed(self.root)
        with self.assertRaises(TaskError) as caught:
            call()
        self.assertEqual(caught.exception.code, 'conflict')
        self.assertEqual(managed(self.root), before)

    def test_keyed_retry_refuses_changed_acknowledged_group_gate_scope(self):
        initialize(self.root)
        for ident in ('01.01', '01.02', 'G01.1'):
            add_task(self.root, ident, title=ident)
        options = dict(reason='Review first item', request_id='review-gate-scope',
                       actions={'acknowledge_gates': ['G01.1']})
        transition_tasks(self.root, ['01.01'], 'unplanned', **options)
        add_task(self.root, '01.03', title='New member of the acknowledged gate')
        self.assert_stale(lambda: transition_tasks(
            self.root, ['01.01'], 'unplanned', **options))

    def prepare_reentry(self):
        initialize(self.root)
        add_task(self.root, '02.01', title='Prerequisite')
        add_task(self.root, '02.02', title='Additional prerequisite')
        add_task(self.root, '01.01', title='Reconsidered item', requires=['02.01'])
        transition_tasks(self.root, ['01.01'], 'unplanned', reason='Withdraw')
        return dict(reason='Fresh commitment', placement={'01.01': 'group-only'})

    def test_revision_binds_dependency_closure_activated_by_reentry(self):
        options = self.prepare_reentry()
        revision = DispositionRevision.capture(Tracker(self.root), ['01.01'], 'planned', **options)
        edit_task(self.root, '02.01', changes={'requires': ['02.02']})
        self.assert_stale(lambda: transition_tasks(
            self.root, ['01.01'], 'planned', expected_revision=revision, **options))

    def test_revision_binds_completion_of_newly_activated_prerequisite(self):
        options = self.prepare_reentry()
        done_task(self.root, '02.01', message='Prior successful upstream result')
        revision = DispositionRevision.capture(Tracker(self.root), ['01.01'], 'planned', **options)
        reopen_task(self.root, '02.01', reason='Revisit upstream work')
        self.assert_stale(lambda: transition_tasks(
            self.root, ['01.01'], 'planned', expected_revision=revision, **options))

    def prepare_views(self):
        initialize(self.root)
        add_task(self.root, '01.01', title='Retained idea')
        config = self.root / 'queuetie.toml'
        config.write_text(config.read_text() + '\n[views]\npending = "PENDING.md"\n')
        change_state(self.root, 'sync')

    def test_transition_with_configured_views_publishes_complete_final_generation(self):
        self.prepare_views()
        updated, report = transition_tasks(self.root, ['01.01'], 'unplanned', reason='Reconsider')
        self.assertTrue(report['changed'])
        self.assertEqual(updated.tasks['01.01'].disposition, 'unplanned')
        check_project(Tracker(self.root), generated=True, strict_evidence=True)

    def test_pending_planning_does_not_publish_views_and_recovers_with_views(self):
        self.prepare_views()
        view = self.root / 'PENDING.md'
        before_view = (view.read_bytes(), view.stat().st_mtime_ns)
        before_tasks = (self.root / 'TASKS.md').read_bytes()

        def fail_before_catalogue(path, text):
            if path.name == 'TASKS.md':
                raise OSError('review interruption before catalogue')
            atomic_write(path, text)

        with mock.patch('queuetie.operations.atomic_write', side_effect=fail_before_catalogue):
            with self.assertRaisesRegex(OSError, 'review interruption'):
                transition_tasks(self.root, ['01.01'], 'unplanned', reason='Reconsider')
        self.assertEqual((view.read_bytes(), view.stat().st_mtime_ns), before_view)
        self.assertEqual((self.root / 'TASKS.md').read_bytes(), before_tasks)
        state = json.loads((self.root / 'task-state.json').read_text())
        self.assertIsNotNone(state['pending_planning'])
        self.assertEqual(state['planning_events'], [])
        change_state(self.root, 'sync')
        updated = Tracker(self.root)
        self.assertEqual(len(updated.state['planning_events']), 1)
        self.assertEqual(updated.tasks['01.01'].disposition, 'unplanned')
        check_project(updated, generated=True, strict_evidence=True)
