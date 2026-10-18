"""26.04 editor generations and real competing writers preserve unplanned identity."""
import json
import multiprocessing
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
from unittest import mock

from queuetie.authoring import prepare_editor
from queuetie.commitments import disposition_tasks
from queuetie.errors import TaskError
from queuetie.lifecycle import restore_task
from queuetie.notes import note_task
from queuetie.operations import edit_task, change_state
from queuetie.removal import remove_tasks
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker
from unplanned_lifecycle_support import (
    UnplannedLifecycleCase, create, retained, managed, IDENT, ALIAS,
)


def paused_removal(root, pipe):
    from queuetie.operations import atomic_write as real
    from queuetie.removal import remove_tasks
    count = 0
    def write(path, text):
        nonlocal count
        real(path, text)
        count += 1
        if count == 2:
            pipe.send('catalogue-published')
            pipe.recv()
    try:
        with mock.patch('queuetie.operations.atomic_write', side_effect=write):
            remove_tasks(root, [ALIAS])
    finally:
        pipe.close()


class UnplannedLifecycleFreshnessTests(UnplannedLifecycleCase):
    def draft(self):
        # A no-op editor that exists on every POSIX host (macOS has /usr/bin/true only).
        with mock.patch.dict(os.environ, {'EDITOR': shutil.which('true'), 'VISUAL': ''}):
            draft = prepare_editor(self.root, 'edit', ALIAS)
        self.addCleanup(draft.discard)
        return draft

    def test_editor_on_exact_alias_accepts_independent_notes_and_task_edits(self):
        initial = create(self.root)
        draft = self.draft()
        note_task(self.root, ALIAS, message='Progress during editor session', request_id='concurrent-note')
        edit_task(self.root, '02.01', changes={'description': 'Independent work advanced'})
        edit_task(self.root, ALIAS, changes={'description': 'Edited review scope'}, expected_revision=draft.revision)
        tracker = self.strict()
        self.assert_review_only(tracker)
        self.assertEqual(tracker.tasks['02.01'].description, 'Independent work advanced')
        self.assertEqual(tracker.state['planning_events'], initial.state['planning_events'])
        self.assertEqual(tracker.file_bytes('done'), initial.file_bytes('done'))
        self.assertEqual(tracker.state['notes'][-1]['request_id'], 'concurrent-note')

    def test_editor_cannot_cross_retire_restore_even_when_definition_bytes_match(self):
        initial = create(self.root)
        draft = self.draft()
        remove_tasks(self.root, [ALIAS])
        restore_task(self.root, ALIAS)
        self.assertEqual(Tracker(self.root).catalogue_text, initial.catalogue_text)
        before = managed(self.root)
        with self.assertRaises(TaskError) as caught:
            edit_task(self.root, ALIAS, changes={'description': 'Stale draft'}, expected_revision=draft.revision)
        self.assertEqual(caught.exception.code, 'conflict')
        self.assertEqual(managed(self.root), before)
        self.assert_review_only(self.strict())

    def test_editor_cannot_cross_planning_roundtrip_or_reason_amendment(self):
        create(self.root)
        for change in ('roundtrip', 'amendment'):
            with self.subTest(change=change):
                draft = self.draft()
                before_text = Tracker(self.root).catalogue_text
                if change == 'roundtrip':
                    disposition_tasks(self.root, [ALIAS], 'planned', reason='Fresh delivery', group_only=True)
                    disposition_tasks(self.root, [ALIAS], 'unplanned', reason='Return to review')
                else:
                    disposition_tasks(self.root, [ALIAS], 'unplanned', reason='Revised rationale', amend_reason=True)
                self.assertEqual(Tracker(self.root).catalogue_text, before_text)
                before = managed(self.root)
                with self.assertRaises(TaskError) as caught:
                    edit_task(self.root, ALIAS, changes={'description': 'Stale scope'}, expected_revision=draft.revision)
                self.assertEqual(caught.exception.code, 'conflict')
                self.assertEqual(managed(self.root), before)

    def test_model_prepublication_rejects_independent_planning_change_without_losing_it(self):
        initial = create(self.root)
        captured = []
        def validate(proposal):
            disposition_tasks(self.root, [ALIAS], 'planned', group_only=True, reason='Concurrent explicit commitment')
            captured.append(managed(self.root))
        with self.assertRaises(TaskError) as caught:
            edit_task(self.root, ALIAS, changes={'model_override': {'provider': 'missing', 'spec': 'new'}},
                      _model_validator=validate)
        self.assertEqual(caught.exception.code, 'conflict')
        self.assertEqual(managed(self.root), captured[0])
        tracker = self.strict()
        self.assertEqual(tracker.tasks[IDENT].model_override, initial.tasks[IDENT].model_override)
        self.assertEqual(tracker.tasks[IDENT].disposition, 'planned')

    def test_real_independent_writers_preserve_both_changes_and_retained_planning_history(self):
        initial = create(self.root)
        env = dict(os.environ, PYTHONPATH=str(Path(__file__).resolve().parents[1] / 'src'))
        args = [('remove', ALIAS), ('edit', '02.01', '--description', 'Concurrent independent edit'),
                ('note', '02.01', '--message', 'Concurrent independent observation', '--request-id', 'parallel-note')]
        processes = [subprocess.Popen([sys.executable, '-B', '-m', 'queuetie', '--root', str(self.root), *words, '--json'],
                                      env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                     for words in args]
        try:
            for process in processes:
                out, err = process.communicate(timeout=30)
                self.assertEqual(process.returncode, 0, out + err)
        finally:
            for process in processes:
                if process.poll() is None:
                    process.kill()
                process.communicate()
        tracker = self.strict()
        self.assert_review_only(tracker)
        self.assertEqual(tracker.tasks['02.01'].description, 'Concurrent independent edit')
        self.assertEqual(tracker.state['notes'][-1]['request_id'], 'parallel-note')
        self.assertEqual(tracker.state['planning_events'], initial.state['planning_events'])
        self.assertEqual(tracker.file_bytes('done'), initial.file_bytes('done'))
        restore_task(self.root, ALIAS)
        self.assert_review_only(self.strict())

    def test_killed_writer_and_competing_recoverers_publish_one_native_removal(self):
        initial = create(self.root, custom=True, crlf=True)
        context = multiprocessing.get_context('spawn')
        parent, child = context.Pipe()
        process = context.Process(target=paused_removal, args=(self.root, child))
        try:
            process.start()
            self.assertTrue(parent.poll(20), 'writer did not reach the publication barrier')
            self.assertEqual(parent.recv(), 'catalogue-published')
            process.kill()
            process.join(10)
            self.assertEqual(process.exitcode, -signal.SIGKILL)
        finally:
            if process.is_alive():
                process.kill()
                process.join(5)
            parent.close()
            child.close()
        pending = json.loads(initial.config.state.read_text())
        self.assertIsNotNone(pending['pending_removal'])
        env = dict(os.environ, PYTHONPATH=str(Path(__file__).resolve().parents[1] / 'src'))
        workers = [subprocess.Popen([sys.executable, '-B', '-m', 'queuetie', '--root', str(self.root), *words],
                   env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                   for words in (('sync', '--json'), ('remove', ALIAS, '--json'))]
        try:
            for worker in workers:
                out, err = worker.communicate(timeout=30)
                self.assertEqual(worker.returncode, 0, out + err)
        finally:
            for worker in workers:
                if worker.poll() is None:
                    worker.kill()
                worker.communicate()
        tracker = self.strict()
        self.assertEqual(retained(tracker), retained(initial))
        self.assert_review_only(tracker)
        self.assertEqual(sum(e['operation'] == 'remove' for e in tracker.state['lifecycle']), 1)
        restore_task(self.root, ALIAS)
        self.assertEqual(self.strict().catalogue_text, initial.catalogue_text)
