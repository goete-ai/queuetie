"""47.04: native release renames (docs/CONTAINER-RENAMES.md).

One previewed, revision-checked operation renames a set of releases at once,
rewrites live references, records one `renamed` scope-history event that
reports and baselines follow, and never changes an accepted contract.
"""
from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
import io
import json
from pathlib import Path
import re
import tempfile
import unittest

from queuetie.api import ApiError, Project
from queuetie.cli import main
from queuetie.errors import TaskError
from queuetie.scope_history import validate_state
from queuetie.tracker import Tracker


class RenameCase(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='qt renames ')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve() / 'tracker'
        self.project = Project(self.root)
        command = self.project.command
        command('initialize')
        for ident in ('01.01', '01.02', '02.01', '03.01', 'G41.1', 'G42.1', 'G51.1', 'G52.1'):
            command('add_task', dict(ident=ident, title='Work ' + ident))
        command('change_milestone', dict(operation='add', ident='m1', title='M1', items=['01.01'], gate='G41.1',
                                         convert_gate=True))
        command('change_milestone', dict(operation='add', ident='m2', title='M2', items=['02.01'], gate='G42.1',
                                         convert_gate=True))
        command('change_release', dict(operation='add', ident='v1', title='Version one', gate='G51.1',
                                       convert_gate=True, commitments=[{'milestone': 'm1'}],
                                       requires=['milestone:m1:acceptance']))
        command('change_release', dict(operation='add', ident='v2', title='Version two', gate='G52.1',
                                       convert_gate=True, commitments=[{'milestone': 'm2'}],
                                       requires=['milestone:m2:acceptance'],
                                       start_requires=['release:v1:acceptance']))
        command('edit_task', dict(ident='01.02', changes=dict(after=['release:v1:acceptance'])))
        # A dormant reference on an off-plan idea is rewritten too.
        command('add_task', dict(ident='03.02', title='Idea', disposition='unplanned', reason='Later.',
                                 requires=['release:v2:acceptance']))
        command('record_baseline', dict(name='before'))

    def cli(self, *args, expected=0):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            try:
                code = main(['--root', str(self.root), *args, '--json'])
            except SystemExit as error:
                code = error.code
        self.assertEqual(code, expected, out.getvalue() + err.getvalue())
        envelope = json.loads(out.getvalue() if expected == 0 else err.getvalue())
        return envelope['data'] if expected == 0 else envelope['error']

    def rename(self, *pairs):
        args = [a for pair in pairs for a in ('--release', pair)]
        preview = self.cli('rename', *args, '--dry-run')
        applied = self.cli('rename', *args, '--expected-revision', preview['generation_revision'])
        return preview, applied

    def files(self):
        return {p.name: p.read_bytes() for p in self.root.iterdir() if p.is_file()}


class RenameTests(RenameCase):
    def test_pending_release_rename_previews_then_rewrites_live_references(self):
        before = self.files()
        preview = self.cli('rename', '--release', 'v1=first', '--dry-run')
        self.assertEqual(self.files(), before)  # a preview writes nothing
        self.assertEqual(preview['renames'], [{'kind': 'release', 'from': 'v1', 'to': 'first'}])
        self.assertTrue(preview['dry_run'] and preview['changed'])
        self.assertEqual(preview['history_event'], {'change': 'renamed', 'renames': preview['renames']})
        self.assertEqual(sorted((r['holder'], r['field']) for r in preview['rewritten_references']),
                         [('release v2', 'start.requires'), ('task 01.02', 'after')])
        self.assertIn('generation_revision', preview)
        self.cli('rename', '--release', 'v1=first', '--expected-revision', preview['generation_revision'])
        tracker = Tracker(self.root)
        self.assertEqual(list(tracker.releases), ['first', 'v2'])
        first = tracker.releases['first']
        self.assertEqual((first.title, first.gate, first.commitments), ('Version one', 'G51.1', ({'milestone': 'm1'},)))
        self.assertEqual(tracker.tasks['01.02'].metadata['after'], ['release:first:acceptance'])
        self.assertEqual(tracker.releases['v2'].start_barrier, {'requires': ['release:first:acceptance']})
        self.assertIn('## Release first — Version one', tracker.catalogue_text)
        self.assertNotIn('release:v1:', tracker.catalogue_text)
        self.assertEqual(self.cli('check', '--generated', '--strict-evidence')['result'], 'ok')

    def test_applying_needs_a_current_review_token(self):
        error = self.cli('rename', '--release', 'v1=first', expected=2)
        self.assertEqual(error['code'], 'invalid_arguments')
        preview = self.cli('rename', '--release', 'v1=first', '--dry-run')
        self.project.command('edit_task', dict(ident='03.01', changes=dict(priority=7)))
        before = self.files()
        error = self.cli('rename', '--release', 'v1=first', '--expected-revision', preview['generation_revision'],
                         expected=2)
        self.assertEqual(error['details']['reason'], 'stale_revision')
        self.assertEqual(self.files(), before)

    def test_two_release_names_swap_in_one_call(self):
        self.rename('v1=v2', 'v2=v1')
        tracker = Tracker(self.root)
        self.assertEqual({name: r.gate for name, r in tracker.releases.items()}, {'v2': 'G51.1', 'v1': 'G52.1'})
        # The release that waited for the old v1 now waits for that release under its new name.
        self.assertEqual(tracker.releases['v1'].start_barrier, {'requires': ['release:v2:acceptance']})
        self.assertEqual(tracker.tasks['01.02'].metadata['after'], ['release:v2:acceptance'])
        self.assertEqual(tracker.tasks['03.02'].metadata['requires'], ['release:v1:acceptance'])
        self.assertEqual(self.cli('check', '--generated', '--strict-evidence')['result'], 'ok')

    def test_invalid_requests_are_refused_before_any_write(self):
        before = self.files()
        cases = (
            (('v9=x',), 'unknown_identity', None),
            (('v1=v2',), 'conflict', 'duplicate_identity'),
            (('v1=v1',), 'invalid_arguments', 'invalid_request'),
            (('v1=a', 'v1=b'), 'invalid_arguments', 'invalid_request'),
            (('v1=a', 'v2=a'), 'invalid_arguments', 'invalid_request'),
            (('v1=Not_Kebab',), 'invalid_arguments', 'invalid_request'),
            (('v1',), 'invalid_arguments', None),
        )
        for pairs, code, reason in cases:
            with self.subTest(pairs=pairs):
                args = [a for pair in pairs for a in ('--release', pair)]
                error = self.cli('rename', *args, '--dry-run', expected=2)
                self.assertEqual(error['code'], code)
                if reason:
                    self.assertEqual(error['details']['reason'], reason)
        with self.assertRaises(ApiError) as caught:
            self.project.command('rename_containers', {'renames': [{'kind': 'milestone', 'from': 'm1', 'to': 'x'}]},
                                 dry_run=True)
        self.assertEqual(caught.exception.code, 'invalid_arguments')
        self.assertEqual(self.files(), before)

    def test_python_api_matches_the_cli(self):
        renames = [{'kind': 'release', 'from': 'v2', 'to': 'second'}]
        api = self.project.command('rename_containers', {'renames': renames}, dry_run=True).data
        cli = self.cli('rename', '--release', 'v2=second', '--dry-run')
        for key in ('renames', 'rewritten_references', 'history_event', 'configuration', 'views', 'revision'):
            self.assertEqual(api[key], cli[key], key)
        snapshot = self.project.capture()
        self.project.command('rename_containers', {'renames': renames}, expected_revision=snapshot.revision)
        self.assertEqual(list(Tracker(self.root).releases), ['v1', 'second'])


class AcceptedScopeTests(RenameCase):
    def accept_v1(self):
        for ident, message in (('01.01', 'Built.'), ('G41.1', 'Accept m1.'), ('G51.1', 'Accept v1.')):
            self.cli('done', ident, '-m', message)

    def test_a_release_with_a_complete_gate_is_refused_until_reopened(self):
        self.accept_v1()
        before = self.files()
        error = self.cli('rename', '--release', 'v1=first', '--dry-run', expected=2)
        self.assertEqual((error['code'], error['details']['reason']), ('conflict', 'completed_claims'))
        self.assertEqual(error['details']['reopen_required'], ['G51.1'])
        self.assertEqual(self.files(), before)
        self.cli('reopen', 'G51.1', '--reason', 'Rename the release.')
        self.rename('v1=first')
        self.assertIn('first', Tracker(self.root).releases)

    def test_a_release_named_by_another_accepted_scope_is_refused(self):
        # m2's acceptance gate requires v1's acceptance through a typed reference,
        # so its frozen contract names v1. A release's typed boundaries are its
        # acceptance, so such a contract always comes with v1's own accepted gate.
        self.project.command('change_milestone', dict(operation='edit', ident='m2', requires=['release:v1:acceptance']))
        self.accept_v1()
        self.cli('done', '02.01', '-m', 'Built.')
        self.cli('done', 'G42.1', '-m', 'Accept m2.')
        error = self.cli('rename', '--release', 'v1=first', '--dry-run', expected=2)
        self.assertEqual(error['details']['reason'], 'completed_claims')
        self.assertEqual(error['details']['reopen_required'], ['G51.1'])

    def test_an_accepted_name_is_never_recycled_for_another_release(self):
        self.accept_v1()
        self.cli('reopen', 'G51.1', '--reason', 'Rename the release.')
        self.rename('v1=first')
        error = self.cli('rename', '--release', 'v2=v1', '--dry-run', expected=2)
        self.assertEqual(error['details']['reason'], 'recycled_identity')
        self.assertEqual(error['details']['gates'], ['G51.1'])
        # The accepted release itself may take its old name back.
        self.rename('first=v1')
        self.assertEqual(Tracker(self.root).releases['v1'].gate, 'G51.1')


class ConfigurationTests(RenameCase):
    def configure(self, text):
        config = self.root / 'queuetie.toml'
        config.write_text(config.read_text() + text)
        self.project.command('sync')

    def test_roadmap_filters_and_split_pages_follow_the_rename(self):
        self.configure('\n[views]\nroadmap = "ROADMAP.md"\n'
                       'roadmap_filters = { releases = ["v1", "v2"], split = "release" }  # keep\n')
        preview, _ = self.rename('v1=first')
        self.assertEqual(preview['configuration']['roadmap_filters']['after']['releases'], ['first', 'v2'])
        self.assertEqual(preview['views'], {'removed': ['ROADMAP/release-v1.md'], 'added': ['ROADMAP/release-first.md']})
        config = (self.root / 'queuetie.toml').read_text()
        self.assertIn('roadmap_filters = { releases = ["first", "v2"], split = "release" }  # keep', config)
        self.assertFalse((self.root / 'ROADMAP' / 'release-v1.md').exists())
        self.assertTrue((self.root / 'ROADMAP' / 'release-first.md').exists())
        self.assertEqual(self.cli('check', '--generated', '--strict-evidence')['result'], 'ok')

    def test_a_filter_that_cannot_be_rewritten_in_place_is_refused(self):
        self.configure('\n[views]\nroadmap = "ROADMAP.md"\nroadmap_filters = { releases = ["v\\u0031"] }\n')
        before = self.files()
        error = self.cli('rename', '--release', 'v1=first', '--dry-run', expected=2)
        self.assertEqual(error['details']['reason'], 'configuration_rewrite')
        self.assertEqual(self.files(), before)


class HistoryTests(RenameCase):
    def test_history_records_one_renamed_event_and_reports_follow_it(self):
        self.rename('v1=v2', 'v2=v1')
        tracker = Tracker(self.root)
        self.assertEqual(tracker.state['schema'], 13)
        events = tracker.state['scope_history']['events']
        renamed = [e for e in events if e['change'] == 'renamed']
        self.assertEqual(len(renamed), 1)
        self.assertEqual(renamed[0]['renames'], [{'kind': 'release', 'from': 'v1', 'to': 'v2'},
                                                 {'kind': 'release', 'from': 'v2', 'to': 'v1'}])
        self.assertEqual(renamed[0]['cause'], {'operation': 'rename', 'operation_id': None})
        # No removal and addition, attributed or not.
        after = events[events.index(renamed[0]):]
        self.assertEqual([e['change'] for e in after], ['renamed'])
        baseline = self.cli('baseline', 'show', 'before')
        self.assertEqual(baseline['scopes'], [])
        self.assertEqual(baseline['renamed'], [{'scope': 'release:v1', 'renamed_from': 'release:v2'},
                                               {'scope': 'release:v2', 'renamed_from': 'release:v1'}])
        report = self.cli('baseline', 'report', '--since', 'before', '--release', 'v1')
        row, = report['scopes']
        self.assertEqual((row['scope'], row['renamed_from']), ('release:v1', 'release:v2'))
        self.assertEqual((row['added']['tasks'], row['removed']['tasks']), (0, 0))
        self.assertEqual(row['since']['members'], row['until']['members'])

    def test_change_reports_show_one_renamed_row(self):
        snapshot = self.project.capture()
        self.rename('v2=second')
        report = self.project.changes(snapshot).data
        rows = [r for r in report['containers'] if r['kind'] == 'release']
        self.assertEqual([(r['name'], r['change'], r['renamed_from']) for r in rows], [('second', 'renamed', 'v2')])

    def test_renamed_events_are_validated(self):
        self.rename('v1=first')
        state = Tracker(self.root).state
        validate_state(state)
        index = next(i for i, e in enumerate(state['scope_history']['events']) if e['change'] == 'renamed')

        def broken(change):
            value = deepcopy(state)
            change(value, value['scope_history']['events'][index])
            return value
        cases = {
            'older schema': lambda s, e: s.update(schema=12),
            'unknown kind': lambda s, e: e['renames'][0].update(kind='label'),
            'self rename': lambda s, e: e['renames'][0].update(to=e['renames'][0]['from']),
            'extra field': lambda s, e: e.update(scope={'kind': 'release', 'name': 'v1'}),
            'empty': lambda s, e: e.update(renames=[]),
            'onto a live scope': lambda s, e: e['renames'][0].update(to='v2'),
        }
        for name, change in cases.items():
            with self.subTest(name):
                with self.assertRaises(TaskError):
                    validate_state(broken(change))

    def test_hand_renames_stay_unattributed(self):
        tasks = self.root / 'TASKS.md'
        text = tasks.read_text()
        tasks.write_text(re.sub(r'release:v1:', 'release:first:', text).replace('## Release v1 —', '## Release first —'))
        self.project.command('sync')
        events = Tracker(self.root).state['scope_history']['events']
        self.assertFalse(any(e['change'] == 'renamed' for e in events))
        self.assertEqual({(e['change'], e['scope']['name'], e['cause']['operation']) for e in events[-2:]},
                         {('removed', 'v1', 'unattributed'), ('added', 'first', 'unattributed')})

    def test_archived_definitions_keep_their_names(self):
        self.project.command('remove_tasks', dict(identifiers=['01.02']))
        archived = deepcopy(Tracker(self.root).state['removed']['01.02'])
        self.rename('v1=first')
        self.assertEqual(Tracker(self.root).state['removed']['01.02'], archived)
        self.assertEqual(self.cli('check', '--generated', '--strict-evidence')['result'], 'ok')


if __name__ == '__main__':
    unittest.main()
