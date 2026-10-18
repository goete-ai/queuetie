"""26.03 generated review is separate organization, with captured raw definitions."""
from copy import deepcopy
import json
from pathlib import Path
from unittest import mock

from disposition_storage_support import PAIR, forbid_providers, managed, store
from queuetie.disposition_operations import transition_tasks
from queuetie.errors import TaskError
from queuetie.lifecycle import restore_task
from queuetie.notes import note_task
from queuetie.operations import change_state, done_task, edit_task, initialize
from queuetie.removal import remove_tasks
from queuetie.sequence_ops import change_sequence
from queuetie.snapshots import capture_project
from queuetie.storage import decode_json
from queuetie.tracker import Tracker
from queuetie.views import MARKER, render_views
from test_native_workflow import NativeCase


class UnplannedReviewViewsTests(NativeCase):
    def review_views(self):
        self.views('review="reading/INTAKE.md"\nreview_title="Idea review"\nreview_intro="Review before commitment."\n')

    def rendered(self):
        return (self.root / 'reading/INTAKE.md').read_text(encoding='utf-8')

    def test_full_review_includes_raw_metadata_and_links_without_delivery_structure(self):
        self.review_views()
        self.add('01.01', title='Delivered parent')
        self.add('G01.1', title='Acceptance')
        change_sequence(self.root, 'add', 'delivery', title='Delivery sequence', items=['01.01', 'G01.1'])
        done_task(self.root, '01.01', message='Passed parent')
        done_task(self.root, 'G01.1', message='Passed gate')
        journal = Tracker(self.root).file_bytes('done')
        self.add('01.02', title='Idea \u202e`[not a link](ignored)`', disposition='unplanned', parent='01.01',
                 description='Retained **scope**.\n\nDetails café.', labels=['research'], aliases=['idea'],
                 model_override=deepcopy(PAIR), requires=['G01.1'])
        note_task(self.root, 'idea', message='Observed behavior, not implementation')
        tracker = Tracker(self.root)
        before = managed(self.root)
        with forbid_providers():
            self.checked()
            outputs = render_views(tracker, tracker._files)
        text = outputs[tracker.root / 'reading/INTAKE.md']  # canonical root (macOS /private/var)
        self.assertEqual(text, self.rendered())
        self.assertTrue(text.startswith(MARKER))
        for fragment in ('# Idea review', 'Review before commitment.', 'Retained items: 1.',
                         '## Group 01 — organizational review', 'Raw definition metadata',
                         'Retained **scope**.', 'Notes and decision history:',
                         '../TASKS.md#todo-01-02', 'Organizational parent:',
                         'not implementation order or delivery/gate membership'):
            self.assertIn(fragment, text)
        raw = json.loads(text.split('```json\n', 1)[1].split('\n```', 1)[0])
        self.assertEqual(raw, tracker.status('idea')['metadata'])
        self.assertNotIn('\u202e', text)
        self.assertNotIn('- [ ]', text)
        self.assertNotIn('- [x]', text)
        self.assertNotIn('Sequence: `delivery`', text)
        self.assertNotIn('Closing gate:', text)
        self.assertEqual(tracker.file_bytes('done'), journal)
        self.assertTrue(tracker.tasks['G01.1'].done)
        self.assertEqual(tracker.status('idea')['delivery_membership'], dict(group_gates=[], sequence=None))
        self.assertEqual(managed(self.root), before)

    def test_generated_todo_and_pending_link_review_without_recommending_it(self):
        self.review_views()
        self.add('01.01', disposition='unplanned', title='Captured idea')
        tracker = Tracker(self.root)
        for path in (self.root / '.queuetie/QUEUE.md', self.root / 'TODO.md'):
            text = path.read_text()
            self.assertIn('## Unplanned review', text)
            self.assertIn('status --review --limit 50 --offset 0', text)
            self.assertIn('Retained items: 1.', text)
            self.assertIn('1 unplanned', text)
        self.assertEqual(tracker.plan()['forecast'], [])
        self.assertEqual(tracker.ready_units(), [])
        self.assertNotIn('Captured idea', (self.root / 'DEFERRED.md').read_text())
        self.assertNotIn('Captured idea', (self.root / 'DONE.md').read_text())
        self.assertIn('Captured idea', self.rendered())
        self.checked()

    def test_mutations_update_review_but_only_explicit_disposition_or_retirement_leaves_it(self):
        self.review_views()
        self.add('01.01', disposition='unplanned', title='Alpha idea')
        self.add('01.02', disposition='unplanned', title='Beta idea')
        self.add('01.03', disposition='unplanned', title='Gamma idea')
        original_journal = Tracker(self.root).file_bytes('done')
        edit_task(self.root, '01.01', changes=dict(priority=0, labels=['changed'], description='New review scope'))
        note_task(self.root, '01.01', message='A review observation')
        self.assertIn('New review scope', self.rendered())
        self.assertIn('Alpha idea', self.rendered())
        self.cli('disposition', '01.01', '--to', 'planned', '--group-only', '--reason', 'Fresh delivery')
        transition_tasks(self.root, ['01.02'], 'rejected', reason='Choose not to implement')
        remove_tasks(self.root, ['01.03'])
        text = self.rendered()
        self.assertIn('No live unplanned items await review.', text)
        self.assertNotIn('Alpha idea', text)
        self.assertNotIn('Beta idea', text)
        self.assertNotIn('Gamma idea', text)
        self.assertIn('Beta idea', (self.root / 'TODO.md').read_text())
        self.assertEqual(Tracker(self.root).file_bytes('done'), original_journal)
        restore_task(self.root, '01.03')
        self.assertIn('Gamma idea', self.rendered())
        self.checked()

    def test_legacy_completed_review_explains_capture_without_fabricating_success(self):
        self.review_views()
        self.add('01.01', title='Historical idea')
        done_task(self.root, '01.01', message='Historical success')
        journal = Tracker(self.root).file_bytes('done')
        store(self.root, 'unplanned')
        change_state(self.root, 'sync')
        text = self.rendered()
        self.assertIn('Planning disposition: unplanned. Lifecycle: done.', text)
        self.assertIn('not a current delivery commitment or resolution of review', text)
        self.assertNotIn('- [x]', text)
        self.assertEqual(Tracker(self.root).file_bytes('done'), journal)
        self.checked()

    def test_captured_review_reads_old_definitions_and_decisions_without_live_io(self):
        self.review_views()
        self.add('01.01', title='Captured idea', disposition='unplanned', reason='Original capture')
        note_task(self.root, '01.01', message='Original note')
        snapshot = capture_project(self.root)
        files = deepcopy(snapshot.files)
        transition_tasks(self.root, ['01.01'], 'rejected', reason='Later decision')
        self.assertNotIn('Captured idea', self.rendered())
        with forbid_providers(), mock.patch('queuetie.tracker.git_head', side_effect=AssertionError('live HEAD')):
            historical = Tracker(self.root, config=snapshot.config, policy=snapshot.policy,
                                 state=decode_json(files[snapshot.config.state], 'captured state'),
                                 catalogue_text=files[snapshot.config.tasks].decode('utf-8'),
                                 _head=snapshot.head, _today=snapshot.today)
            historical._files = dict(files)
            with mock.patch.object(Path, 'read_bytes', side_effect=AssertionError('live file read')):
                rows = historical.review()
                text = render_views(historical, files)[historical.root / 'reading/INTAKE.md']
                history = historical.status('01.01', history=True)
        self.assertEqual(rows['review_count'], 1)
        self.assertEqual(rows['items'][0]['planning_decision']['reason'], 'Original capture')
        self.assertEqual(text, files[historical.root / 'reading/INTAKE.md'].decode())
        self.assertEqual(history['disposition'], 'unplanned')
        self.assertTrue(any(e['operation'] == 'note' for e in history['history']))
        self.assertEqual(files, snapshot.files)

    def test_review_output_ownership_and_intro_capture_use_normal_publication_guards(self):
        self.review_views()
        self.add('01.01', disposition='unplanned')
        path = self.root / 'reading/INTAKE.md'
        path.write_text('# Handwritten document\nDo not overwrite.\n')
        before = managed(self.root)
        with self.assertRaisesRegex(TaskError, 'refusing to overwrite'):
            edit_task(self.root, '01.01', changes=dict(title='Must not publish'))
        self.assertEqual(managed(self.root), before)
        self.assertEqual(Tracker(self.root).tasks['01.01'].title, 'Task 01.01')

    def test_review_intro_file_custom_path_modes_and_generated_staleness(self):
        (self.root / 'INTRO.md').write_text('Review introduction café.\n')
        self.views('review="reading/INTAKE.md"\nreview_intro_file="INTRO.md"\n')
        self.add('01.01', disposition='unplanned')
        output = self.root / 'reading/INTAKE.md'
        output.chmod(0o640)
        self.assertIn('Review introduction café.', self.rendered())
        (self.root / 'INTRO.md').write_text('Updated introduction.\n')
        with self.assertRaisesRegex(TaskError, 'stale generated views'):
            self.checked()
        change_state(self.root, 'sync')
        self.assertEqual(output.stat().st_mode & 0o777, 0o640)
        self.assertIn('Updated introduction.', self.rendered())
        self.checked()

    def test_review_configuration_rejects_collisions_and_invalid_presentation(self):
        from queuetie.config import Config
        for settings in ('review="TASKS.md"', 'review_title="Missing output"',
                         'review="REVIEW.md"\nreview_intro="Inline"\nreview_intro_file="INTRO.md"',
                         'review="../outside.md"'):
            with self.subTest(settings=settings):
                (self.root / 'queuetie.toml').write_text('schema=1\n[views]\n' + settings + '\n')
                with self.assertRaises(TaskError):
                    Config.load(self.root)
