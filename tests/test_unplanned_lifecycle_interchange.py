"""26.04 coherent imports, clones and snapshots do not invent decision provenance."""
from copy import deepcopy
import json
from pathlib import Path
import shutil
import tempfile
from unittest import mock

from disposition_storage_support import store
from queuetie.comparison import compare_catalogues
from queuetie.commitments import disposition_tasks
from queuetie.errors import TaskError
from queuetie.lifecycle import restore_task
from queuetie.operations import initialize, add_task, change_state, edit_task
from queuetie.removal import remove_tasks
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker
from queuetie.views import render_views
from unplanned_lifecycle_support import (
    UnplannedLifecycleCase, create, retained, managed, forbid_providers, IDENT, ALIAS,
)


class UnplannedInterchangeTests(UnplannedLifecycleCase):
    def test_catalogue_only_adoption_keeps_disposition_but_has_unknown_history(self):
        source = create(self.root, custom=True, crlf=True)
        with tempfile.TemporaryDirectory() as directory, forbid_providers():
            target = Path(directory)
            path = target / 'TASKS.md'
            path.write_bytes(source.file_bytes('tasks'))
            path.chmod(0o640)
            initialize(target)
            imported = Tracker(target)
            self.assert_review_only(imported)
            self.assertEqual(imported.file_bytes('tasks'), source.file_bytes('tasks'))
            self.assertEqual(imported.tasks[IDENT].metadata, source.tasks[IDENT].metadata)
            self.assertIsNone(imported.status(ALIAS)['planning_decision'])
            self.assertFalse(imported.state.get('planning_events'))
            self.assertEqual(imported.status(ALIAS, history=True)['history'], [])
            self.assertEqual(imported.config.tasks.stat().st_mode & 0o777, 0o640)

    def test_complete_custom_path_clone_preserves_exact_state_journal_and_retired_alias(self):
        source = create(self.root, custom=True, crlf=True, views=True)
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
            self.assertEqual(cloned.file_bytes('done'), source.file_bytes('done'))
            self.assertEqual(cloned.status(ALIAS, history=True), source.status(ALIAS, history=True))
            restore_task(target, ALIAS)
            self.assert_review_only(self.strict(target))
            self.assertNotIn(IDENT, Tracker(self.root).tasks)
            self.assertEqual(Tracker(self.root).state, source.state)

    def test_held_snapshot_retains_live_history_and_rendering_after_later_changes(self):
        captured = create(self.root, custom=True, views=True)
        history = captured.status(ALIAS, history=True)
        views = render_views(captured, captured._files)
        original_files = deepcopy(captured._files)
        remove_tasks(self.root, [ALIAS])
        restore_task(self.root, ALIAS)
        disposition_tasks(self.root, [ALIAS], 'planned', reason='Later actual commitment', group_only=True)
        edit_task(self.root, ALIAS, changes={'description': 'Later source definition'})
        before = managed(self.root)
        with forbid_providers(), mock.patch.object(Path, 'read_bytes', side_effect=AssertionError('live file read')):
            self.assertEqual(captured.status(ALIAS, history=True), history)
            self.assertEqual(render_views(captured, captured._files), views)
            self.assert_review_only(captured)
            self.assertEqual(captured._files, original_files)
        self.assertEqual(managed(self.root), before)
        self.assertEqual(Tracker(self.root).tasks[IDENT].disposition, 'planned')

    def test_retired_snapshot_does_not_project_restored_or_replanned_present(self):
        create(self.root)
        remove_tasks(self.root, [ALIAS])
        captured = Tracker(self.root)
        old = captured.status(ALIAS, history=True)
        restore_task(self.root, ALIAS)
        disposition_tasks(self.root, [ALIAS], 'planned', reason='Later plan', group_only=True)
        with forbid_providers():
            self.assertEqual(captured.status(ALIAS, history=True), old)
            self.assertEqual(old['status'], 'removed')
            self.assertEqual(old['disposition'], 'unplanned')
            self.assertFalse(old['live'])
            self.assertEqual(captured.resolve_id(ALIAS), IDENT)

    def test_compare_reports_definition_disposition_changes_not_execution_or_incoming_history(self):
        initial = create(self.root, custom=True, crlf=True)
        incoming = self.root / 'incoming.md'
        incoming.write_bytes(initial.file_bytes('tasks'))
        disposition_tasks(self.root, [ALIAS], 'planned', reason='Current commitment', group_only=True)
        before = managed(self.root)
        with forbid_providers():
            result = compare_catalogues(Tracker(self.root), incoming)
        self.assertEqual(result['state_changes'], [])
        self.assertEqual(result['definition_changes'], [])
        self.assertEqual(result['disposition_changes'], [dict(task=IDENT, local_disposition='planned',
            incoming_disposition='unplanned', local_complete=False, incoming_complete=False)])
        self.assertEqual(result['metadata_changes'][0]['fields']['disposition'],
                         dict(local='planned', incoming='unplanned'))
        self.assertEqual(managed(self.root), before)
        self.assertEqual(incoming.read_bytes(), initial.file_bytes('tasks'))

    def test_legacy_missing_field_defaults_planned_in_live_archive_and_each_capture(self):
        initialize(self.root)
        add_task(self.root, IDENT, title='Old definition', aliases=[ALIAS])
        remove_tasks(self.root, [ALIAS])
        tracker = Tracker(self.root)
        state = deepcopy(tracker.state)
        for key in ('lifecycle', 'pending_lifecycle', 'completions', 'pending_completion'):
            state.pop(key)
        state['schema'] = 3
        atomic_write(tracker.config.state, json.dumps(state))
        before = managed(self.root)
        with forbid_providers():
            legacy = Tracker(self.root)
            row = legacy.status(ALIAS, history=True)['history'][0]
            self.assertEqual(row['disposition'], 'planned')
            self.assertIsNone(row['planning_decision'])
            self.assertIsNone(row['operation_id'])
            self.assertEqual(managed(self.root), before)
            restore_task(self.root, ALIAS)
            self.assertEqual(Tracker(self.root).tasks[IDENT].disposition, 'planned')
            disposition_tasks(self.root, [ALIAS], 'unplanned', reason='New explicit decision')
            history = self.strict().status(ALIAS, history=True)
            self.assertEqual(history['disposition'], 'unplanned')
            first = next(e for e in history['history'] if e['operation'] == 'remove')
            self.assertEqual(first['disposition'], 'planned')
            self.assertIsNone(first['planning_decision'])
            self.assertNotIn('"disposition"', first['archived_definition'])

    def test_oldest_schema_two_adoption_preserves_bytes_and_absent_planned_metadata(self):
        initialize(self.root)
        add_task(self.root, IDENT, title='Oldest supported definition', aliases=[ALIAS])
        tracker = Tracker(self.root)
        self.assertEqual(tracker.state['schema'], 2)
        raw = tracker.file_bytes('tasks')
        before = managed(self.root)
        with forbid_providers():
            initialize(self.root)
            self.assertEqual(managed(self.root), before)
            self.assertEqual(Tracker(self.root).tasks[IDENT].disposition, 'planned')
            self.assertNotIn('disposition', Tracker(self.root).tasks[IDENT].metadata)
            edit_task(self.root, ALIAS, changes={'labels': ['old']})
            remove_tasks(self.root, [ALIAS])
            restored, _ = restore_task(self.root, ALIAS)
            self.assertEqual(restored.tasks[IDENT].disposition, 'planned')
            self.assertNotIn('disposition', restored.tasks[IDENT].metadata)
            self.assertNotIn(b'"disposition"', raw)

    def test_invalid_imported_disposition_or_contradictory_state_publishes_nothing(self):
        source = create(self.root)
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            path = target / 'TASKS.md'
            path.write_bytes(source.file_bytes('tasks').replace(b'"unplanned"', b'"UNPLANNED"'))
            before = managed(target)
            with self.assertRaises(TaskError):
                initialize(target)
            self.assertEqual(managed(target), before)
        before_state = source.state
        task = source.tasks[IDENT]
        metadata = deepcopy(task.metadata)
        metadata.pop('disposition')
        from queuetie.catalogue import serialize_metadata
        changed = source.catalogue_text[:task.metadata_start] + serialize_metadata(metadata) + source.catalogue_text[task.metadata_end:]
        atomic_write(source.config.tasks, changed)
        before = managed(self.root)
        with self.assertRaises(TaskError):
            initialize(self.root)
        self.assertEqual(managed(self.root), before)
        self.assertEqual(json.loads(source.config.state.read_text()), before_state)
