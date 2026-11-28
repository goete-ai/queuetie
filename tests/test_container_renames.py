"""47.04, 47.05 and 47.09: native and bulk release, milestone and sequence renames (docs/CONTAINER-RENAMES.md).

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
            self.project.command('rename_containers', {'renames': [{'kind': 'label', 'from': 'm1', 'to': 'x'}]},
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



class MilestoneSequenceTests(RenameCase):
    """47.05: milestones and sequences rename through the same operation."""

    def setUp(self):
        super().setUp()
        command = self.project.command
        command('change_sequence', dict(operation='add', ident='work', title='Work', items=['01.01', 'G41.1']))
        command('change_sequence', dict(operation='add', ident='other', title='Other', items=['02.01', 'G42.1']))
        command('edit_task', dict(ident='03.01', changes=dict(requires=['sequence:work:acceptance', 'milestone:m2:acceptance'])))
        command('change_milestone', dict(operation='edit', ident='m2', start_after=['sequence:work:implementation']))

    def rename_all(self, *args):
        preview = self.cli('rename', *args, '--dry-run')
        self.cli('rename', *args, '--expected-revision', preview['generation_revision'])
        return preview

    def test_a_milestone_rename_rewrites_commitments_and_typed_references(self):
        preview = self.rename_all('--milestone', 'm1=foundation')
        tracker = Tracker(self.root)
        self.assertEqual(list(tracker.milestones), ['foundation', 'm2'])
        self.assertEqual(tracker.milestones['foundation'].gate, 'G41.1')
        self.assertEqual(tracker.releases['v1'].commitments, ({'milestone': 'foundation'},))
        self.assertEqual(tracker.tasks['G51.1'].metadata['requires'], ['milestone:foundation:acceptance'])
        self.assertIn({'holder': 'release v1', 'field': 'commitments', 'before': ['milestone:m1'],
                       'after': ['milestone:foundation']}, preview['rewritten_references'])
        self.assertEqual(self.cli('check', '--generated', '--strict-evidence')['result'], 'ok')

    def test_a_sequence_rename_rewrites_references_and_advances_epochs(self):
        epochs = Tracker(self.root).state['sequence_epochs']['sequences']
        old = epochs.get('work', 0)
        self.rename_all('--sequence', 'work=build')
        tracker = Tracker(self.root)
        self.assertEqual(list(tracker.sequences), ['build', 'other'])
        self.assertEqual(tracker.sequences['build'].items, ('01.01', 'G41.1'))
        self.assertEqual(tracker.tasks['03.01'].metadata['requires'], ['sequence:build:acceptance', 'milestone:m2:acceptance'])
        self.assertEqual(tracker.milestones['m2'].start_barrier, {'after': ['sequence:build:implementation']})
        epochs = tracker.state['sequence_epochs']['sequences']
        self.assertGreater(epochs['build'], old)
        self.assertGreater(epochs['work'], old)  # retained, so a later reuse of the name is a new incarnation
        self.assertEqual(self.cli('check', '--generated', '--strict-evidence')['result'], 'ok')

    def test_a_release_its_milestone_and_its_sequence_rename_together(self):
        self.rename_all('--release', 'v1=r1', '--milestone', 'm1=r1', '--sequence', 'work=r1-work')
        tracker = Tracker(self.root)
        self.assertEqual((list(tracker.releases), list(tracker.milestones), list(tracker.sequences)),
                         (['r1', 'v2'], ['r1', 'm2'], ['r1-work', 'other']))
        self.assertEqual(tracker.releases['r1'].commitments, ({'milestone': 'r1'},))
        events = tracker.state['scope_history']['events']
        last = events[-1]
        self.assertEqual(last['change'], 'renamed')
        self.assertEqual(last['renames'], [{'kind': 'release', 'from': 'v1', 'to': 'r1'},
                                           {'kind': 'milestone', 'from': 'm1', 'to': 'r1'},
                                           {'kind': 'sequence', 'from': 'work', 'to': 'r1-work'}])
        # No commitment removed and added: the release's commitment follows its milestone.
        # (The sequences were declared after the baseline, so they count as added.)
        shown = {row['scope']: row for row in self.cli('baseline', 'show', 'before')['scopes']}
        self.assertNotIn('release:r1', shown)
        self.assertNotIn('milestone:r1', shown)
        self.assertEqual(shown['sequence:r1-work']['renamed_from'], 'sequence:work')
        report = self.cli('baseline', 'report', '--since', 'before', '--release', 'r1', '--milestone', 'r1')
        self.assertEqual([(r['scope'], r.get('renamed_from'), r['added']['tasks'], r['removed']['tasks'])
                          for r in report['scopes']], [('milestone:r1', 'milestone:m1', 0, 0),
                                                       ('release:r1', 'release:v1', 0, 0)])
        self.assertEqual(self.cli('check', '--generated', '--strict-evidence')['result'], 'ok')

    def test_milestones_and_sequences_swap_names(self):
        self.rename_all('--milestone', 'm1=m2', '--milestone', 'm2=m1', '--sequence', 'work=other', '--sequence', 'other=work')
        tracker = Tracker(self.root)
        self.assertEqual({n: m.gate for n, m in tracker.milestones.items()}, {'m2': 'G41.1', 'm1': 'G42.1'})
        self.assertEqual(tracker.releases['v1'].commitments, ({'milestone': 'm2'},))
        self.assertEqual(tracker.releases['v2'].commitments, ({'milestone': 'm1'},))
        self.assertEqual(tracker.sequences['other'].items, ('01.01', 'G41.1'))
        self.assertEqual(tracker.tasks['03.01'].metadata['requires'], ['sequence:other:acceptance', 'milestone:m1:acceptance'])
        self.assertEqual(self.cli('check', '--generated', '--strict-evidence')['result'], 'ok')

    def test_change_reports_show_renamed_milestones_and_sequences(self):
        snapshot = self.project.capture()
        self.rename_all('--milestone', 'm2=second', '--sequence', 'other=second-work')
        rows = {(r['kind'], r['name']): r for r in self.project.changes(snapshot).data['containers']}
        self.assertEqual((rows[('milestone', 'second')]['change'], rows[('milestone', 'second')]['renamed_from']),
                         ('renamed', 'm2'))
        self.assertEqual(rows[('sequence', 'second-work')]['renamed_from'], 'other')
        self.assertNotIn(('milestone', 'm2'), rows)

    def test_roadmap_milestone_filters_follow_the_rename(self):
        config = self.root / 'queuetie.toml'
        config.write_text(config.read_text() + '\n[views]\nroadmap = "ROADMAP.md"\nroadmap_filters = { milestones = ["m1"] }\n')
        self.project.command('sync')
        preview = self.rename_all('--milestone', 'm1=foundation')
        self.assertEqual(preview['configuration']['roadmap_filters']['after'], {'milestones': ['foundation']})
        self.assertIn('milestones = ["foundation"]', config.read_text())

    def test_completed_closing_gates_and_accepted_closures_are_refused(self):
        for ident, message in (('01.01', 'Built.'), ('G41.1', 'Accept m1.')):
            self.cli('done', ident, '-m', message)
        before = self.files()
        for args in (('--milestone', 'm1=x'), ('--sequence', 'work=x')):
            with self.subTest(args=args):
                error = self.cli('rename', *args, '--dry-run', expected=2)
                self.assertEqual(error['details']['reason'], 'completed_claims')
                self.assertEqual(error['details']['reopen_required'], ['G41.1'])
        self.assertEqual(self.files(), before)
        # A sequence recorded in an accepted closure: once `work` no longer ends in
        # G41.1, m1's accepted scope still names it.
        self.cli('reopen', 'G41.1', '--reason', 'Rescope.')
        self.project.command('edit_task', dict(ident='03.01', changes=dict(requires=['milestone:m2:acceptance'])))
        self.project.command('change_sequence', dict(operation='edit', ident='work', items=['01.01']))
        self.cli('done', 'G41.1', '-m', 'Accept m1 again.')
        error = self.cli('rename', '--sequence', 'work=x', '--dry-run', expected=2)
        self.assertEqual(error['details']['reason'], 'completed_claims')
        self.assertIn('G41.1', error['details']['reopen_required'])

    def test_an_accepted_milestone_name_is_not_recycled(self):
        for ident, message in (('01.01', 'Built.'), ('G41.1', 'Accept m1.')):
            self.cli('done', ident, '-m', message)
        self.cli('reopen', 'G41.1', '--reason', 'Rename.')
        self.cli('rename', '--milestone', 'm1=foundation', '--expected-revision',
                 self.cli('rename', '--milestone', 'm1=foundation', '--dry-run')['generation_revision'])
        error = self.cli('rename', '--milestone', 'm2=m1', '--dry-run', expected=2)
        self.assertEqual(error['details']['reason'], 'recycled_identity')



def pair(kind, old, new):
    return {'kind': kind, 'from': old, 'to': new}


class BulkRenameTests(RenameCase):
    """47.09: a bulk request's leading rename stages before its other operations."""

    def setUp(self):
        super().setUp()
        self.project.command('change_sequence', dict(operation='add', ident='work', title='Work', items=['01.01', 'G41.1']))

    def request(self, renames, *rest, key='bulk:rename'):
        return dict(schema_version=1, request_id=key, operations=[dict(kind='rename', renames=renames), *rest])

    def test_one_apply_renames_a_release_its_milestone_and_its_sequence_and_edits_with_new_names(self):
        raw = self.request([pair('release', 'v1', 'r1'), pair('milestone', 'm1', 'r1'), pair('sequence', 'work', 'r1-work')],
                           dict(kind='edit', target='03.01',
                                changes=dict(requires=['milestone:r1:acceptance', 'sequence:r1-work:acceptance'])))
        events = len(Tracker(self.root).state['scope_history']['events'])
        epochs = Tracker(self.root).state['sequence_epochs']['sequences']
        preview = self.project.preview(raw).data
        self.assertTrue(preview['can_apply'])
        self.assertEqual(preview['history_event']['renames'], preview['renames'])
        self.assertIn('release v2', {row['holder'] for row in preview['rewritten_references']})
        result = self.project.apply(raw, expected_revision=preview['revision'])
        self.assertTrue(result.data['changed'])
        tracker = Tracker(self.root)
        self.assertEqual((list(tracker.releases), list(tracker.milestones), list(tracker.sequences)),
                         (['r1', 'v2'], ['r1', 'm2'], ['r1-work']))
        self.assertEqual(tracker.releases['r1'].commitments, ({'milestone': 'r1'},))
        self.assertEqual(tracker.releases['v2'].start_barrier, {'requires': ['release:r1:acceptance']})
        self.assertEqual(tracker.tasks['03.01'].metadata['requires'], ['milestone:r1:acceptance', 'sequence:r1-work:acceptance'])
        added = tracker.state['scope_history']['events'][events:]
        self.assertEqual([e['change'] for e in added if e['change'] != 'record'], ['renamed'])
        self.assertEqual(len(tracker.state['sequence_transfers'][-1:]), 1)  # one publication, one ledger row
        self.assertGreater(tracker.state['sequence_epochs']['sequences']['r1-work'], epochs.get('work', 0))
        self.assertEqual(self.cli('check', '--generated', '--strict-evidence')['result'], 'ok')
        again = self.project.apply(raw, expected_revision=preview['revision'])
        self.assertTrue(again.already_applied)

    def test_a_swap_works_inside_a_bulk_request(self):
        raw = self.request([pair('release', 'v1', 'v2'), pair('release', 'v2', 'v1')])
        self.project.apply(raw, expected_revision=self.project.preview(raw).revision)
        tracker = Tracker(self.root)
        self.assertEqual({n: r.gate for n, r in tracker.releases.items()}, {'v2': 'G51.1', 'v1': 'G52.1'})
        self.assertEqual(tracker.tasks['01.02'].metadata['after'], ['release:v2:acceptance'])

    def test_later_operations_use_the_new_names(self):
        raw = self.request([pair('sequence', 'work', 'build')],
                           dict(kind='sequence', operation='edit', id='build', fields=dict(title='Build')),
                           dict(kind='release', operation='edit', id='v2', fields=dict(start_requires=['release:v1:acceptance'])))
        self.project.apply(raw, expected_revision=self.project.preview(raw).revision)
        self.assertEqual(Tracker(self.root).sequences['build'].title, 'Build')
        stale = self.request([pair('release', 'v2', 'two')],
                             dict(kind='release', operation='edit', id='v2', fields=dict(title='Old name')), key='bulk:stale')
        with self.assertRaises(ApiError) as caught:
            self.project.preview(stale)
        self.assertEqual(caught.exception.code, 'unknown_identity')

    def test_refusals_match_native_rename_and_bulk_limits(self):
        for ident, message in (('01.01', 'Built.'), ('G41.1', 'Accept m1.')):
            self.cli('done', ident, '-m', message)
        before = self.files()
        cases = (
            (self.request([pair('milestone', 'm1', 'x')]), 'completed_claims'),
            (dict(schema_version=1, request_id='bulk:late', operations=[
                dict(kind='edit', target='03.01', changes=dict(priority=3)),
                dict(kind='rename', renames=[pair('release', 'v2', 'x')])]), 'unsupported_combination'),
            (self.request([pair('release', 'v2', 'x')], dict(kind='rename', renames=[pair('release', 'v1', 'y')])),
             'unsupported_combination'),
            (self.request([pair('release', 'v2', 'v1')]), 'duplicate_identity'),
        )
        for raw, reason in cases:
            with self.subTest(reason=reason):
                with self.assertRaises(ApiError) as caught:
                    self.project.preview(raw)
                self.assertEqual(caught.exception.details.get('reason'), reason)
        self.assertEqual(self.files(), before)

    def test_a_roadmap_filter_rewrite_is_left_to_native_rename(self):
        config = self.root / 'queuetie.toml'
        config.write_text(config.read_text() + '\n[views]\nroadmap = "ROADMAP.md"\nroadmap_filters = { releases = ["v1"] }\n')
        self.project.command('sync')
        with self.assertRaises(ApiError) as caught:
            self.project.preview(self.request([pair('release', 'v1', 'first')]))
        self.assertEqual(caught.exception.details.get('reason'), 'configuration_rewrite')

    def test_an_interrupted_bulk_rename_recovers_once_with_its_history(self):
        from unittest import mock
        from queuetie.operations import change_state
        from queuetie.storage import atomic_write
        raw = self.request([pair('milestone', 'm2', 'second'), pair('sequence', 'work', 'build')])
        revision = self.project.preview(raw).revision
        calls = []
        def write(target, text):
            calls.append(target)
            atomic_write(target, text)
            if len(calls) == 2:
                raise OSError('injected after replace')
        with mock.patch('queuetie.operations.atomic_write', side_effect=write), self.assertRaises(ApiError):
            self.project.apply(raw, expected_revision=revision)
        change_state(self.root, 'sync')
        tracker = Tracker(self.root)
        self.assertIsNone(tracker.state['pending_transfer'])
        self.assertEqual((list(tracker.milestones), list(tracker.sequences)), (['m1', 'second'], ['build']))
        self.assertEqual(tracker.releases['v2'].commitments, ({'milestone': 'second'},))
        renamed = [e for e in tracker.state['scope_history']['events'] if e['change'] == 'renamed']
        self.assertEqual(len(renamed), 1)
        self.assertEqual(self.cli('check', '--generated', '--strict-evidence')['result'], 'ok')
        self.assertTrue(self.project.apply(raw, expected_revision=revision).already_applied)



class RestoreThroughRenameTests(RenameCase):
    """44.15: restoring an archived definition follows renames made after its removal."""

    def test_a_restored_reference_names_the_renamed_release(self):
        self.project.command('remove_tasks', dict(identifiers=['01.02']))
        archive = deepcopy(Tracker(self.root).state['removed']['01.02'])
        self.rename('v1=first')
        self.assertEqual(Tracker(self.root).state['removed']['01.02'], archive)  # the archive is a retained record
        before = self.files()
        preview = self.cli('restore', '01.02', '--dry-run')
        self.assertEqual(self.files(), before)
        self.assertEqual(preview['reference_mapping'],
                         [{'reference': 'release:v1:acceptance', 'restored': 'release:first:acceptance'}])
        result = self.cli('restore', '01.02')
        self.assertEqual(result['reference_mapping'], preview['reference_mapping'])
        tracker = Tracker(self.root)
        self.assertEqual(tracker.tasks['01.02'].metadata['after'], ['release:first:acceptance'])
        removal = next(row for row in tracker.state['lifecycle'] if row['operation'] == 'remove')
        self.assertEqual(removal['archives']['01.02'], archive)  # the lifecycle ledger keeps the old name
        self.assertEqual(self.cli('check', '--generated', '--strict-evidence')['result'], 'ok')

    def test_a_reused_name_is_refused_rather_than_rebound(self):
        self.project.command('remove_tasks', dict(identifiers=['01.02']))
        self.rename('v1=v2', 'v2=v1')  # "v1" now names the other release
        before = self.files()
        error = self.cli('restore', '01.02', '--dry-run', expected=2)
        self.assertEqual((error['code'], error['details']['reason']), ('conflict', 'reused_reference'))
        self.assertEqual((error['details']['reference'], error['details']['renamed_to']), ('release:v1:acceptance', 'v2'))
        self.assertEqual(self.cli('restore', '01.02', expected=2)['details']['reason'], 'reused_reference')
        self.assertEqual(self.files(), before)

    def test_references_to_unrenamed_containers_are_unchanged(self):
        self.project.command('remove_tasks', dict(identifiers=['01.02']))
        self.rename('v2=second')
        preview = self.cli('restore', '01.02', '--dry-run')
        self.assertNotIn('reference_mapping', preview)
        self.cli('restore', '01.02')
        self.assertEqual(Tracker(self.root).tasks['01.02'].metadata['after'], ['release:v1:acceptance'])

    def test_milestone_and_sequence_references_follow_too(self):
        self.project.command('change_sequence', dict(operation='add', ident='work', title='Work', items=['01.01', 'G41.1']))
        self.project.command('add_task', dict(ident='04.01', title='Later', requires=['milestone:m1:acceptance'],
                                              after=['sequence:work:implementation']))
        self.project.command('remove_tasks', dict(identifiers=['04.01']))
        self.rename_kinds('--milestone', 'm1=foundation', '--sequence', 'work=build')
        result = self.cli('restore', '04.01')
        self.assertEqual(sorted(r['restored'] for r in result['reference_mapping']),
                         ['milestone:foundation:acceptance', 'sequence:build:implementation'])
        task = Tracker(self.root).tasks['04.01']
        self.assertEqual((task.metadata['requires'], task.metadata['after']),
                         (['milestone:foundation:acceptance'], ['sequence:build:implementation']))
        self.assertEqual(self.cli('check', '--generated', '--strict-evidence')['result'], 'ok')

    def test_an_interrupted_mapped_restore_recovers_once(self):
        from unittest import mock
        from queuetie.operations import change_state
        from queuetie.storage import atomic_write
        self.project.command('remove_tasks', dict(identifiers=['01.02']))
        self.rename('v1=first')
        calls = []
        def write(target, text):
            calls.append(target)
            atomic_write(target, text)
            if len(calls) == 2:
                raise OSError('injected after replace')
        with mock.patch('queuetie.operations.atomic_write', side_effect=write), self.assertRaises(Exception):
            self.project.command('restore_task', dict(ident='01.02'))
        change_state(self.root, 'sync')
        tracker = Tracker(self.root)
        self.assertIsNone(tracker.state['pending_lifecycle'])
        self.assertEqual(tracker.tasks['01.02'].metadata['after'], ['release:first:acceptance'])
        self.assertEqual(self.cli('check', '--generated', '--strict-evidence')['result'], 'ok')

    def rename_kinds(self, *args):
        preview = self.cli('rename', *args, '--dry-run')
        self.cli('rename', *args, '--expected-revision', preview['generation_revision'])


if __name__ == '__main__':
    unittest.main()
