"""38.04: progress and scope-change reports over recorded scope history.

Reports must match a replay of recorded events exactly and never invent history
before the observation start. These tests compare report ends with the actual
project state captured at the same moments, over fixture projects with
overlapping scopes, reopened and repeated completions, withdrawal and
recommitment, removal and restore, release commitments and daily series.
"""
from contextlib import contextmanager
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
from unittest import mock

from queuetie.api import Project
from queuetie.baselines import record_baseline
from queuetie.commitments import disposition_tasks
from queuetie.disposition_operations import transition_tasks
from queuetie.errors import TaskError
from queuetie.lifecycle import reopen_task, restore_task
from queuetie.milestone_ops import change_milestone
from queuetie.operations import add_task, done_task, edit_task, initialize
from queuetie.release_ops import change_release
from queuetie.removal import remove_tasks
from queuetie.scope_history import tracker_membership
from queuetie.scope_reports import scope_report
from queuetie.tracker import Tracker
from disposition_storage_support import managed
from test_product import ProductCase

FIXTURE = Path(__file__).resolve().parent / 'fixtures/plymux'


@contextmanager
def at(day, hour=12):
    moment = datetime(2026, 3, day, hour, tzinfo=timezone.utc)
    with mock.patch('queuetie.clock.now_utc', return_value=moment), \
            mock.patch('queuetie.clock.today_utc', return_value=moment.date()):
        yield


def actual(tracker, scope):
    """Independently computed membership, commitment and completion of a scope now."""
    membership = tracker_membership(tracker)
    if scope[0] == 'release':
        members = set()
        for row in membership.get(scope, {}).values():
            members |= ({row['task']} if 'task' in row else
                        set(membership.get(('milestone', row['milestone']), {}).values()))
    else:
        members = set(membership.get(scope, {}).values())
    committed = {i for i in members if tracker.tasks[i].disposition == 'planned'}
    split = lambda ids: dict(tasks=len({i for i in ids if not i.startswith('G')}),
                             gates=len({i for i in ids if i.startswith('G')}))
    return dict(members=split(members), committed=split(committed),
                done=split({i for i in committed if tracker.tasks[i].done}))


SCOPES = [('project', None), ('label', 'ui'), ('label', 'core'), ('milestone', 'm'), ('release', 'v1')]


class ScopeReportCase(ProductCase):
    def report(self, **options):
        return scope_report(Tracker(self.root), labels=['ui', 'core'], milestones=['m'], releases=['v1'],
                            project=True, **options)

    def build(self):
        """A recorded history across five days with every kind of change."""
        with at(1):
            initialize(self.root)
            for ident in ('01.01', '01.02', '01.03', '01.04', 'G42.1', 'G50.1'):
                add_task(self.root, ident, title=ident, labels=['ui'] if ident in ('01.01', '01.02') else [])
            edit_task(self.root, '01.03', changes={'labels': ['core', 'ui']})
            change_milestone(self.root, 'add', 'm', title='M', items=['01.01', '01.02'], gate='G42.1',
                             convert_gate=True)
            change_release(self.root, 'add', 'v1', title='V1', gate='G50.1', convert_gate=True,
                           commitments=[{'milestone': 'm'}], requires=['G42.1'])
        with at(2):
            done_task(self.root, '01.01', message='First cycle.')
            done_task(self.root, '01.03', message='Done before the baseline.')
        with at(3):
            record_baseline(self.root, 'review-1')
            self.at_baseline = {s: actual(Tracker(self.root), s) for s in SCOPES}
            reopen_task(self.root, '01.01', reason='Regression')
            done_task(self.root, '01.01', message='Second cycle.')
            done_task(self.root, '01.02', message='Completed after the baseline.')
            done_task(self.root, 'G42.1', message='Milestone accepted.')
        with at(5):
            disposition_tasks(self.root, ['01.04'], 'unplanned', reason='Not now')
            change_release(self.root, 'edit', 'v1', commitments=[{'milestone': 'm'}, {'task': '01.03'}])
            remove_tasks(self.root, ['01.03'], allow_done=True)
            restore_task(self.root, '01.03')
            add_task(self.root, '01.05', title='Late addition', labels=['ui'])
            transition_tasks(self.root, ['01.04'], 'planned', reason='Back in scope',
                             placement={'01.04': 'group-only'})


class ScopeReportTests(ScopeReportCase):

    def test_report_ends_match_the_project_at_each_moment(self):
        self.build()
        now = {s: actual(Tracker(self.root), s) for s in SCOPES}
        report = self.report(since='review-1')
        rows = {r['scope']: r for r in report['scopes']}
        names = {s: s[0] if s[1] is None else f'{s[0]}:{s[1]}' for s in SCOPES}
        for scope in SCOPES:
            with self.subTest(scope=scope):
                self.assertEqual(rows[names[scope]]['since'], self.at_baseline[scope])
                self.assertEqual(rows[names[scope]]['until'], now[scope])
        self.assertEqual(report['unrecorded_changes'], 0)

    def test_measures_overlap_reopening_and_repeated_cycles(self):
        self.build()
        report = self.report(since='review-1', identities=True)
        rows = {r['scope']: r for r in report['scopes']}
        ui = rows['label:ui']
        self.assertEqual(ui['completed']['identities'], ['01.01', '01.02'])
        self.assertEqual(ui['completed']['cycles'], 2)  # 01.01's second cycle and 01.02
        self.assertEqual(ui['reopened']['identities'], ['01.01'])
        self.assertEqual(ui['added']['identities'], ['01.05'])
        self.assertEqual(ui['added']['causes']['01.05']['operation'], 'add')
        milestone = rows['milestone:m']
        self.assertEqual(milestone['completed']['identities'], ['01.01', '01.02'])
        release = rows['release:v1']
        self.assertEqual(release['added']['identities'], ['01.03'])  # a task commitment joins the derived scope
        project = rows['project']
        self.assertEqual((project['completed']['tasks'], project['completed']['gates']), (2, 1))  # gates apart
        self.assertEqual(project['withdrawn']['identities'], ['01.04'])
        self.assertEqual(project['recommitted']['identities'], ['01.04'])
        # Overlap: 01.01 counts in ui, m, v1 and project rows but once in the combined total.
        combined = report['combined']
        self.assertEqual(combined['completed']['identities'], ['01.01', '01.02', 'G42.1'])
        self.assertEqual(combined['completed']['cycles'], 3)
        self.assertIn('Do not sum rows', report['notice'])
        # Removal and restore of a completed task keeps its completion.
        core = rows['label:core']
        self.assertEqual(core['until']['done'], dict(tasks=1, gates=0))
        self.assertEqual((core['added']['tasks'], core['removed']['tasks']), (0, 0))

    def test_from_observation_and_between_positions(self):
        self.build()
        report = self.report()
        self.assertEqual(report['interval']['since']['position'], 0)
        self.assertTrue(report['interval']['since']['observation_start'])
        ui = {r['scope']: r for r in report['scopes']}['label:ui']
        # History began on day 1 with an empty catalogue: everything is "added",
        # and nothing is reported as completed before observation.
        self.assertEqual(ui['since']['members'], dict(tasks=0, gates=0))
        self.assertEqual(ui['completed_before_observation'], dict(tasks=0, gates=0))
        middle = record_position = self.report(since='review-1')['interval']['since']['position']
        between = self.report(from_position=0, until_position=middle)
        self.assertEqual({r['scope']: r['until'] for r in between['scopes']},
                         {r['scope']: r['since'] for r in self.report(since='review-1')['scopes']})
        self.assertEqual(self.report(until='review-1')['interval']['until']['position'], record_position)
        with self.assertRaises(TaskError) as caught:
            self.report(from_position=5, until_position=2)
        self.assertEqual(caught.exception.code, 'invalid_arguments')

    def test_daily_series_starts_at_observation_and_never_before(self):
        self.build()
        series = self.report(series=True)['series']
        self.assertEqual(series['history_begins'], '2026-03-01')
        points = {r['scope']: r['points'] for r in series['scopes']}['milestone:m']
        self.assertEqual([p['date'] for p in points],
                         ['2026-03-01', '2026-03-02', '2026-03-03', '2026-03-04', '2026-03-05'])
        self.assertEqual([p['done']['tasks'] for p in points], [0, 1, 2, 2, 2])  # day 4 repeats day 3
        self.assertEqual(points[3]['position'], points[2]['position'])
        by_time = self.report(since_time='2026-03-03', until_time='2026-03-03T23:59:59+00:00')
        self.assertEqual(by_time['interval']['since']['position'], points[1]['position'])
        self.assertEqual(by_time['interval']['until']['position'], points[2]['position'])
        with self.assertRaises(TaskError) as caught:
            self.report(since_time='2026-02-28')
        self.assertEqual(caught.exception.details['reason'], 'before_observation')

    def test_adopted_fixture_reports_earlier_completions_as_before_observation(self):
        for name in ('TASKS.md', 'TODO.md', 'DONE.md', 'task-state.json'):
            shutil.copy2(FIXTURE / name, self.root / name)
        initialize(self.root, optional_groups=['13'])
        tracker = Tracker(self.root)
        self.assertEqual(scope_report(tracker)['history_id'], None)  # says so; invents nothing
        done = {i for i, t in tracker.tasks.items() if t.done}
        edit_task(self.root, '06.99', also=['06.100'], changes={'labels': ['review']})
        report = scope_report(Tracker(self.root), project=True, labels=['review'])
        project, review = report['scopes']
        before = project['completed_before_observation']
        self.assertEqual(before['tasks'] + before['gates'], len(done))
        self.assertEqual((project['completed']['tasks'], project['completed']['gates']), (0, 0))
        self.assertEqual(review['added']['tasks'], 2)
        self.assertEqual(review['since']['members'], dict(tasks=0, gates=0))

    def test_reads_are_read_only_and_api_cli_agree(self):
        self.build()
        before = managed(self.root)
        api = Project(self.root).capture().scope_report(since='review-1', labels=['ui'])
        self.assertEqual(api.data, scope_report(Tracker(self.root), since='review-1', labels=['ui']))
        out = self.cli('baseline', 'report', '--since', 'review-1', '--label', 'ui', '--json').stdout
        self.assertEqual(json.loads(out)['data'], api.data)
        text = self.cli('baseline', 'report', '--since', 'review-1', '--label', 'ui', '--identities').stdout
        self.assertIn('completed: 2 tasks, 0 gates (2 cycles): 01.01, 01.02', text)
        self.assertIn('nothing earlier is known', text)
        self.assertEqual(managed(self.root), before)
        error = json.loads(self.cli('baseline', 'report', '--since', 'missing', '--json', expected=2).stderr)
        self.assertEqual(error['error']['code'], 'unknown_identity')
        mismatch = json.loads(self.cli('baseline', 'report', '--history-id', '0' * 32, '--json', expected=2).stderr)
        self.assertEqual(mismatch['error']['details']['reason'], 'history_mismatch')

    def test_unrecorded_changes_are_counted_not_reported(self):
        self.build()
        path = self.root / 'TASKS.md'
        path.write_text(path.read_text().replace('"labels": ["ui"]', '"labels": ["core", "ui"]', 1))
        report = self.report()
        self.assertEqual(report['unrecorded_changes'], 1)
        core = {r['scope']: r for r in report['scopes']}['label:core']
        self.assertEqual(core['until']['members'], dict(tasks=1, gates=0))  # the history, not the hand edit

    def test_bounded_identities(self):
        self.build()
        report = self.report(identities=True, member_limit=1)
        added = {r['scope']: r for r in report['scopes']}['project']['added']
        self.assertEqual(len(added['identities']), 1)
        self.assertEqual(added['more'], added['tasks'] + added['gates'] - 1)
        counts = self.report()
        self.assertNotIn('identities', {r['scope']: r for r in counts['scopes']}['project']['added'])
