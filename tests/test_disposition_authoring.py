"""Planning eligibility guards on real authoring, editor and recovery paths."""
from copy import deepcopy
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shlex
import sys
import tempfile
import uuid
from unittest import mock

from queuetie.authoring import prepare_editor
from queuetie.completion_state import digest, state_digest, upgrade_state
from queuetie.config import Config
from queuetie.disposition_operations import transition_tasks
from queuetie.errors import TaskError
from queuetie.evidence import completion_evidence
from queuetie.notes import note_task
from queuetie.operations import add_task, change_state, done_task, edit_task, initialize
from queuetie.sequence_ops import change_sequence
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker
from disposition_storage_support import forbid_providers, store
from test_product import ProductCase


class DispositionAuthoringTests(ProductCase):
    def create(self, disposition, *, legacy=False, optional=False):
        initialize(self.root, optional_groups=['13'] if optional else None)
        ident = '13.01' if optional else '01.01'
        add_task(self.root, ident, title='Retained idea café', aliases=['idea'], priority=0,
                 model_override={'provider': 'not-installed', 'spec': 'Keep opaque request'})
        add_task(self.root, '02.01', title='Independent planned work', aliases=['work'])
        if legacy:
            store(self.root, disposition, ident=ident)
        else:
            transition_tasks(self.root, [ident], disposition, reason='Explicit planning decision')
        return ident

    def managed(self):
        return {path: (path.read_bytes(), path.stat().st_mtime_ns, path.stat().st_mode)
                for path in Config.load(self.root).managed_paths() if path.exists()}

    def refused(self, call):
        before = self.managed()
        with self.assertRaises(TaskError) as caught:
            call()
        self.assertEqual(caught.exception.code, 'conflict')
        self.assertEqual(self.managed(), before)
        return caught.exception

    def test_each_offplan_disposition_rejects_direct_implementation_in_legacy_and_managed_states(self):
        for disposition in ('unplanned', 'rejected'):
            for legacy in (False, True):
                for optional in (False, True):
                    with self.subTest(disposition=disposition, legacy=legacy, optional=optional), \
                            tempfile.TemporaryDirectory(prefix='queuetie-authoring-') as directory:
                        original_root, self.root = self.root, Path(directory)
                        try:
                            ident = self.create(disposition, legacy=legacy, optional=optional)
                            for include_optional in (False, True):
                                options = {'include_optional': include_optional}
                                calls = (lambda: change_state(self.root, 'select', ident='idea', reason='Explicit request', **options),
                                         lambda: change_state(self.root, 'defer', ident='idea', reason='Wait', **options),
                                         lambda: change_state(self.root, 'defer', ident='idea', reason='Wait', until='2000-01-01', **options),
                                         lambda: done_task(self.root, 'idea', message='Cannot claim delivery', **options),
                                         lambda: done_task(self.root, 'idea', no_message=True, dry_run=True, **options))
                                for call in calls:
                                    with forbid_providers():
                                        error = self.refused(call)
                                    self.assertIn('planned work', str(error))
                                    self.assertEqual(error.details['off_plan'], [ident])
                        finally:
                            self.root = original_root

    def test_cli_rejects_execution_with_optional_overrides_without_any_publication(self):
        self.create('rejected', optional=True)
        for args in (('select', 'idea', '--reason', 'Explicit request'),
                     ('select', 'idea', '--reason', 'Explicit request', '--resolve-model'),
                     ('defer', 'idea', '--reason', 'Wait'),
                     ('defer', 'idea', '--reason', 'Wait', '--until', '2000-01-01'),
                     ('done', 'idea', '--message', 'Not delivered'),
                     ('done', 'idea', '--no-message', '--dry-run')):
            with self.subTest(args=args):
                before = self.managed()
                result = self.cli(*args, '--include-optional', '--json', expected=2)
                self.assertEqual(result.stdout, '')
                error = json.loads(result.stderr)['error']
                self.assertEqual(error['code'], 'conflict')
                self.assertEqual(error['details']['off_plan'], ['13.01'])
                self.assertEqual(self.managed(), before)

    def test_offplan_done_editor_is_refused_before_a_process_or_draft_is_created(self):
        self.create('unplanned', optional=True)
        marker = self.root / 'editor-was-launched'
        editor = self.root / 'editor.py'
        editor.write_text('from pathlib import Path\nPath(' + repr(str(marker)) + ').write_text("ran")\n')
        with mock.patch.dict(os.environ, {'VISUAL': '', 'EDITOR': shlex.join([sys.executable, str(editor)])}):
            self.refused(lambda: prepare_editor(self.root, 'done', 'idea', include_optional=True))
        self.assertFalse(marker.exists())

    def completion_draft(self, ident):
        editor = self.root / 'completion_editor.py'
        editor.write_text('import sys\nfrom pathlib import Path\n'
                          'Path(sys.argv[1]).write_text("Authored completion evidence.\\n")\n')
        with mock.patch.dict(os.environ, {'VISUAL': '', 'EDITOR': shlex.join([sys.executable, str(editor)])}):
            draft = prepare_editor(self.root, 'done', ident)
        self.addCleanup(draft.discard)
        return draft

    def test_done_editor_revision_rejects_a_new_commitment_with_identical_source(self):
        self.setup_tasks()
        original = Tracker(self.root).tasks['01.01'].body
        draft = self.completion_draft('01.01')
        transition_tasks(self.root, ['01.01'], 'unplanned', reason='Withdraw this commitment')
        transition_tasks(self.root, ['01.01'], 'planned', reason='Make a new commitment',
                         placement={'01.01': 'group-only'})
        self.assertEqual(Tracker(self.root).tasks['01.01'].body, original)
        self.refused(lambda: done_task(self.root, '01.01', message=draft.text, expected_revision=draft.revision))
        self.refused(lambda: done_task(self.root, '01.01', message=draft.text,
                                      expected_revision=draft.revision, dry_run=True))
        self.assertTrue(draft.path.exists())
        self.assertEqual(draft.path.read_text(), draft.text)
        self.assertEqual(Tracker(self.root).state['completions'], {})
        fresh = self.completion_draft('01.01')
        done_task(self.root, '01.01', message=fresh.text, expected_revision=fresh.revision)
        self.assertTrue(Tracker(self.root).tasks['01.01'].done)

    def test_done_editor_revision_allows_unrelated_planning_and_progress_notes(self):
        self.setup_tasks()
        draft = self.completion_draft('01.01')
        transition_tasks(self.root, ['01.02'], 'rejected', reason='Independent decision')
        note_task(self.root, '01.01', message='Progress observation during the editor session')
        done_task(self.root, '01.01', message=draft.text, expected_revision=draft.revision)
        tracker = Tracker(self.root)
        self.assertTrue(tracker.tasks['01.01'].done)
        self.assertFalse(tracker.tasks['01.02'].done)
        self.assertEqual(tracker.tasks['01.02'].disposition, 'rejected')

    def test_sequence_membership_requires_planning_including_mixed_batches_and_previews(self):
        self.create('unplanned')
        change_sequence(self.root, 'add', 'delivery', title='Delivery', items=['02.01'])
        for dry_run in (False, True):
            self.refused(lambda: change_sequence(self.root, 'edit', 'delivery',
                         title='Do not publish partial title', items=['02.01', 'idea'], dry_run=dry_run))
            self.refused(lambda: change_sequence(self.root, 'add', 'new-sequence',
                         title='Do not add', items=['idea', '02.01'], dry_run=dry_run))
        before = self.managed()
        self.cli('edit', '--sequence', 'delivery', '--items', 'work', 'idea', '--dry-run', expected=2)
        self.assertEqual(self.managed(), before)
        tracker = Tracker(self.root)
        self.assertEqual(tracker.sequences['delivery'].items, ('02.01',))
        self.assertEqual(tracker.sequences['delivery'].title, 'Delivery')
        self.assertNotIn('new-sequence', tracker.sequences)

    def test_ordinary_priority_parent_and_note_authoring_retains_offplan_identity(self):
        ident = self.create('rejected')
        before = Tracker(self.root)
        with forbid_providers():
            edited = edit_task(self.root, 'idea', changes={'priority': 1, 'parent': 'work',
                               'description': 'Keep this idea available for review.'}, include_optional=True)
            note_task(self.root, 'idea', message='An observation, not a delivery decision.')
        tracker = Tracker(self.root)
        self.assertEqual(edited.tasks[ident].disposition, 'rejected')
        self.assertEqual(tracker.tasks[ident].parent, '02.01')
        self.assertEqual(tracker.tasks[ident].model_override, before.tasks[ident].model_override)
        self.assertEqual(tracker.state['planning_events'], before.state['planning_events'])
        self.assertEqual(tracker.file_bytes('done'), before.file_bytes('done'))
        self.refused(lambda: change_state(self.root, 'select', ident='idea', reason='High priority', include_optional=True))

    def test_expired_legacy_wait_requires_explicit_cleanup_and_never_allows_selection(self):
        self.setup_tasks()
        change_state(self.root, 'defer', ident='01.01', reason='Legacy expired wait', until='2000-01-01')
        store(self.root, 'unplanned')
        before = Tracker(self.root)
        self.refused(lambda: change_state(self.root, 'select', ident='01.01', reason='Expired'))
        self.refused(lambda: change_state(self.root, 'defer', ident='01.01', reason='Renew wait'))
        change_state(self.root, 'sync')
        tracker = Tracker(self.root)
        self.assertEqual(tracker.state, before.state)
        self.assertEqual(tracker.state['deferrals']['01.01'], before.state['deferrals']['01.01'])
        change_state(self.root, 'undefer', ident='01.01')
        tracker = Tracker(self.root)
        self.assertNotIn('01.01', tracker.state['deferrals'])
        self.assertEqual(tracker.state['deferral_events'][-1]['operation'], 'undefer')
        self.assertEqual(tracker.state['deferral_events'][-1]['record'], before.state['deferrals']['01.01'])
        self.assertEqual(tracker.tasks['01.01'].disposition, 'unplanned')

    def test_completed_legacy_offplan_selection_is_preserved_by_sync_and_unrelated_completion(self):
        self.setup_tasks()
        change_state(self.root, 'select', ident='01.01')
        selection = deepcopy(Tracker(self.root).state['current'])
        done_task(self.root, '01.01', message='Historical successful claim')
        store(self.root, 'rejected')
        path = self.root / 'task-state.json'
        state = json.loads(path.read_text())
        state['current'] = selection
        atomic_write(path, json.dumps(state))
        before = Tracker(self.root)
        self.refused(lambda: done_task(self.root, '01.01', message='Historical successful claim'))
        self.refused(lambda: done_task(self.root, '01.01', message='Historical successful claim', dry_run=True))
        change_state(self.root, 'sync')
        self.assertEqual(Tracker(self.root).state, before.state)
        done_task(self.root, '01.02', message='Independent successful work')
        self.assertEqual(Tracker(self.root).state['current'], selection)
        done_task(self.root, '01.02', message='Independent successful work')
        self.assertEqual(Tracker(self.root).state['current'], selection)
        self.assertEqual(Tracker(self.root).state['completions']['01.01'], before.state['completions']['01.01'])

    def test_recovery_cannot_publish_a_legacy_pending_offplan_completion(self):
        ident = self.create('rejected', legacy=True)
        tracker = Tracker(self.root)
        payload = 'A legacy pending claim\n'
        event = {'cycle': uuid.uuid4().hex, 'digest': digest(payload.encode('utf-8')),
                 'recorded_at': datetime.now(timezone.utc).isoformat(timespec='seconds'), 'head': tracker.head}
        journal, _ = completion_evidence(tracker.file_bytes('done').decode('utf-8'), tracker.tasks[ident],
                    payload, event['head'], cycle=event['cycle'], recorded_at=event['recorded_at'],
                    catalogue_link=tracker.config.link('tasks', 'done'), done_name=tracker.config.names['done'])
        task = tracker.tasks[ident]
        catalogue = tracker.catalogue_text[:task.checkbox_offset] + 'x' + tracker.catalogue_text[task.checkbox_offset + 1:]
        state = upgrade_state(tracker.state)
        receipt = {'schema': 1, 'task': ident, 'event': event, 'payload': payload,
                   'before': {key: digest(tracker._files[path]) for key, path in
                              [('tasks', tracker.config.tasks), ('done', tracker.config.done), ('todo', tracker.config.todo),
                               ('config', tracker.config.config_file), ('policy', tracker.config.policy)]},
                   'after': {'tasks': digest(catalogue.encode('utf-8')), 'done': digest(journal.encode('utf-8'))},
                   'state_sha256': state_digest(state), 'files': dict(tracker.config.names)}
        state['pending_completion'] = receipt
        atomic_write(tracker.config.state, json.dumps(state))
        self.refused(lambda: change_state(self.root, 'sync'))
        self.refused(lambda: done_task(self.root, ident, message=payload))
        self.assertEqual(tracker.config.done.read_bytes(), tracker.file_bytes('done'))
        self.assertEqual(tracker.config.tasks.read_bytes(), tracker.file_bytes('tasks'))

    def test_planned_waits_and_deliberate_completion_retain_existing_semantics(self):
        self.setup_tasks()
        change_state(self.root, 'defer', ident='01.01', reason='Pending outside work')
        before = Tracker(self.root)
        self.refused(lambda: change_state(self.root, 'select', ident='01.01'))
        done_task(self.root, '01.01', message='Completed despite the earlier wait')
        tracker = Tracker(self.root)
        self.assertTrue(tracker.tasks['01.01'].done)
        self.assertEqual(tracker.state['deferrals'], before.state['deferrals'])
        self.assertEqual(tracker.state['deferral_events'], before.state['deferral_events'])
        self.assertEqual(len(tracker.state['completions']['01.01']), 1)
