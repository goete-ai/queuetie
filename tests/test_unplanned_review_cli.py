"""26.03 explicit review IDs, empty-queue truth, CLI guards and completions."""
import io
from unittest import mock

from disposition_storage_support import forbid_providers, managed
from queuetie.cli import main
from queuetie.disposition_operations import transition_tasks
from queuetie.operations import initialize, done_task
from queuetie.removal import remove_tasks
from queuetie.shell_completion import suggest
from queuetie.tracker import Tracker
from test_native_workflow import NativeCase


class UnplannedReviewCLITests(NativeCase):
    def ideas(self):
        initialize(self.root, optional_groups=['90'])
        self.add('01.01', disposition='unplanned', title='Idea café\u202e[link](ignored)',
                 aliases=['idea'], labels=['research'], model_override=dict(provider='missing', spec='Raw 雪'))
        self.add('01.02', disposition='unplanned', title='Another idea', labels=['design'])
        self.add('90.01', disposition='unplanned', title='Optional idea', labels=['research'])

    def test_all_unplanned_overview_is_visible_and_never_reports_implemented(self):
        self.ideas()
        before = managed(self.root)
        with forbid_providers():
            summary = self.cli('status')
            human = self.cli('status', json_mode=False)
            review = self.cli('status', '--review')
        self.assertEqual(summary['queue_status'], 'no-planned-work')
        self.assertEqual(summary['planned_pending_tasks'], 0)
        self.assertEqual(summary['review_count'], 3)
        self.assertEqual(review['matched'], 3)
        self.assertIn('Unplanned review (3):', human)
        self.assertIn('does not mean all retained features were implemented', human)
        self.assertIn('status --review --limit 50 --offset 0', human)
        self.assertNotIn('\u202e', human)
        self.assertNotIn('All live planned tasks are complete', human)
        self.assertEqual(managed(self.root), before)

    def test_review_ids_are_an_explicit_page_not_implementation_candidates(self):
        self.ideas()
        before = managed(self.root)
        with forbid_providers():
            self.assertEqual(self.cli('status', '--review', '--id', '--label', 'research', '--sort', 'id',
                                      '--limit', '1', '--offset', '1', json_mode=False), '90.01\n')
            self.assertEqual(self.cli('status', '--review', '--id', '--offset', '100', json_mode=False), '')
            self.assertEqual(self.cli('status', '--review', '--id', '--search', 'missing idea', json_mode=False), '')
            for verb in ('next', 'plan'):
                for flags in ((), ('--include-optional',)):
                    self.assertEqual(self.cli(verb, '--id', *flags, json_mode=False), 'no_task\n')
            report = self.cli('status', '--review', '--id', '--limit', '1')
        self.assertEqual(report['displayed'], 1)
        self.assertEqual(report['matched'], 3)
        self.assertEqual(report['next_offset'], 1)
        self.assertEqual(report['inventory_scope'], 'live-unplanned')
        self.assertEqual(managed(self.root), before)

    def test_filters_and_no_provider_reads_leave_files_and_plan_identical(self):
        self.ideas()
        before = managed(self.root)
        plan = Tracker(self.root).plan()
        with forbid_providers():
            result = self.cli('status', '--review', '--disposition', 'unplanned', '--state', 'pending',
                              '--label', 'research', '--model-provider', 'missing', '--has-model',
                              '--search', 'cafe\u0301', '--min-priority', '0', '--max-priority', '100')
            raw = self.cli('status', 'idea')
            history = self.cli('status', 'idea', '--history')
        self.assertEqual([r['task'] for r in result['items']], ['01.01'])
        self.assertEqual(result['items'][0]['metadata'], raw['metadata'])
        self.assertEqual(history['disposition'], 'unplanned')
        self.assertEqual(Tracker(self.root).plan(), plan)
        self.assertEqual(managed(self.root), before)

    def test_beyond_end_page_explains_matches_without_claiming_no_records(self):
        self.ideas()
        text = self.cli('status', '--review', '--offset', '900', json_mode=False)
        self.assertIn('0 displayed / 3 matched', text)
        self.assertIn('No rows on this page; matching records still exist', text)
        self.assertNotIn('No matching tasks.', text)
        # Review adds a specific page explanation without changing the inherited
        # human wording of the general live/archive disposition inventory.
        legacy = self.cli('status', '--disposition', 'unplanned', '--offset', '900', json_mode=False)
        self.assertIn('0 displayed / 3 matched', legacy)
        self.assertIn('No matching tasks.', legacy)
        self.assertNotIn('No rows on this page;', legacy)
        empty = self.cli('status', '--review', '--search', 'absent', json_mode=False)
        self.assertIn('No matching tasks.', empty)

    def test_empty_removed_only_completed_and_rejected_only_overviews_are_distinct(self):
        initialize(self.root)
        self.assertIn('No live or archived task records.', self.cli('status', json_mode=False))
        self.add('01.01', disposition='unplanned')
        remove_tasks(self.root, ['01.01'])
        text = self.cli('status', json_mode=False)
        self.assertIn('No live task records; 1 archived record remains inspectable.', text)
        self.assertNotIn('All live planned tasks are complete', text)
        self.assertEqual(self.cli('status', '--review')['matched'], 0)
        self.assertEqual(self.cli('status', '--disposition', 'unplanned')['matched'], 1)
        self.add('02.01')
        done_task(self.root, '02.01', message='Actual completion')
        self.assertIn('All live planned tasks are complete', self.cli('status', json_mode=False))
        self.add('03.01', disposition='unplanned')
        transition_tasks(self.root, ['03.01'], 'rejected', reason='Explicit decision')
        summary = self.cli('status')
        self.assertEqual((summary['review_count'], summary['rejected_count'], summary['done']), (0, 1, 1))
        self.assertEqual(summary['queue_status'], 'no-planned-work')
        self.assertNotIn('All live planned tasks are complete', self.cli('status', json_mode=False))

    def test_optional_planned_work_is_not_an_empty_project_or_review_member(self):
        self.ideas()
        self.add('90.02')
        summary = self.cli('status')
        self.assertEqual(summary['planned_pending_tasks'], 1)
        self.assertEqual(summary['optional_excluded_pending'], 1)
        self.assertIn('Optional planned work remains', self.cli('status', json_mode=False))
        self.assertEqual(self.cli('next', '--id', '--include-optional', json_mode=False), '90.02\n')
        self.assertEqual(self.cli('status', '--review', '--include-optional')['review_count'], 3)

    def test_invalid_review_combinations_are_refused_before_discovery(self):
        for flags in (('--id',), ('--id', '--all'), ('--review', '01.01'),
                      ('--review', '--all'), ('--review', '--sequence'), ('--review', '--tree'),
                      ('--review', '--history'), ('--review', '--context'),
                      ('--review', '--dependencies'), ('--review', '--impact'),
                      ('--review', '--disposition', 'rejected'), ('--review', '--disposition', 'planned'),
                      ('--review', '--state', 'removed'), ('--review', '--id', '--resolve-model')):
            with self.subTest(flags=flags), mock.patch('queuetie.cli.Tracker', side_effect=AssertionError('reader called')):
                self.assertEqual(self.cli('status', *flags, code=2)['code'], 'invalid_arguments')
        self.assertEqual(self.files(), {})

    def test_completion_only_suggests_compatible_review_modes_and_static_values(self):
        self.ideas()
        before = managed(self.root)
        with mock.patch('queuetie.shell_completion.Tracker', side_effect=AssertionError('project read')):
            self.assertIn('--review', suggest(['status', '--']))
            self.assertIn('--id', suggest(['status', '--']))
            flags = suggest(['status', '--review', '--'])
            self.assertIn('--id', flags)
            self.assertIn('--label', flags)
            for bad in ('--all', '--tree', '--sequence', '--history', '--dependencies'):
                self.assertNotIn(bad, flags)
            self.assertEqual(suggest(['status', '--review', '--state', '']), ['pending', 'done'])
            self.assertEqual(suggest(['status', '--review', '--disposition', '']), ['unplanned'])
            self.assertEqual(suggest(['status', '--review', '']), [])
            self.assertNotIn('--resolve-model', suggest(['status', '--review', '--id', '--']))
            self.assertNotIn('--review', suggest(['status', '--state', 'removed', '--']))
            self.assertNotIn('--review', suggest(['status', '--sequence', '--']))
            self.assertNotIn('--review', suggest(['status', '01.01', '--']))
            self.assertNotIn('--id', suggest(['status', '--state', 'removed', '--']))
            self.assertNotIn('--id', suggest(['status', '--disposition', 'planned', '--']))
            self.assertNotIn('--id', suggest(['status', '01.01', '--']))
            self.assertIn('--review', suggest(['status', '--id', '--']))
            for bad in ('--all', '--tree', '--sequence', '--history', '--dependencies', '--resolve-model'):
                self.assertNotIn(bad, suggest(['status', '--id', '--']))
        self.assertEqual(managed(self.root), before)

    def test_broken_stdout_and_stderr_use_existing_quiet_pipe_exit(self):
        self.ideas()
        before = managed(self.root)
        class Broken(io.StringIO):
            def write(self, value):
                raise BrokenPipeError('reader closed')
        for flags in (('--review',), ('--review', '--id'), ('--review', '--json')):
            with self.subTest(flags=flags), mock.patch('sys.stdout', Broken()), mock.patch('sys.stderr', io.StringIO()) as err:
                self.assertEqual(main(['--root', str(self.root), 'status', *flags]), 0)
                self.assertEqual(err.getvalue(), '')
        with mock.patch('sys.stdout', io.StringIO()) as out, mock.patch('sys.stderr', Broken()):
            self.assertEqual(main(['--root', str(self.root), 'status', '--review', '--limit', '0', '--json']), 0)
            self.assertEqual(out.getvalue(), '')
        self.assertEqual(managed(self.root), before)
