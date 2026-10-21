"""38.03: named review baselines pinned to scope-history positions.

Each command (record, list, show, retire) through Python, the API and the CLI;
exact retries and request-ID conflicts; stale preview revisions; interrupted
publication and recovery; comparison after later scope changes; retirement
that never alters history; adoption and corruption.
"""
from copy import deepcopy
import json
from unittest import mock

from queuetie.api import ApiError, Project
from queuetie.baselines import baseline_status, record_baseline, retire_baseline
from queuetie.errors import TaskError
from queuetie.lifecycle import restore_task
from queuetie.milestone_ops import change_milestone
from queuetie.notes import note_task
from queuetie.operations import add_task, change_state, edit_task, initialize
from queuetie.release_ops import change_release
from queuetie.removal import remove_tasks
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker
from disposition_storage_support import legacy_state, managed
from test_product import ProductCase


class BaselineCase(ProductCase):
    def setUp(self):
        super().setUp()
        initialize(self.root)
        for ident in ('01.01', '01.02', '01.03', 'G42.1', 'G50.1'):
            add_task(self.root, ident, title=ident, labels=['ui'] if ident == '01.01' else [])
        change_milestone(self.root, 'add', 'm', title='M', items=['01.01'], gate='G42.1', convert_gate=True)
        change_release(self.root, 'add', 'v1', title='V1', gate='G50.1', convert_gate=True,
                       commitments=[{'milestone': 'm'}], requires=['G42.1'])

    def state(self):
        return json.loads((self.root / 'task-state.json').read_text())

    def show(self, name, **options):
        return baseline_status(Tracker(self.root), name, **options)

    def refused(self, call, code, reason=None):
        before = managed(self.root)
        with self.assertRaises(TaskError) as caught:
            call()
        self.assertEqual(caught.exception.code, code)
        if reason is not None:
            self.assertEqual(caught.exception.details['reason'], reason)
        self.assertEqual(managed(self.root), before)
        return caught.exception


class BaselineCommandTests(BaselineCase):

    def test_baseline_recorded_before_scope_changes_still_compares_correctly(self):
        _, report = record_baseline(self.root, 'review-1', note='Sprint 12 review')
        position = report['baseline']['position']
        self.assertEqual(position, len(self.state()['scope_history']['events']))
        self.assertEqual(self.state()['schema'], 12)
        # Scope changes after the baseline.
        edit_task(self.root, '01.02', changes={'add_labels': ['ui']})
        edit_task(self.root, '01.01', changes={'remove_labels': ['ui']})
        add_task(self.root, '01.04', title='New', labels=['ui'])
        change_milestone(self.root, 'edit', 'm', items=['01.01', '01.02'])
        change_release(self.root, 'edit', 'v1', commitments=[{'milestone': 'm'}, {'task': '01.03'}])
        remove_tasks(self.root, ['01.04'])
        result = self.show('review-1')
        self.assertEqual(result['baseline']['events_since'], result['position'] - position)
        rows = {r['scope']: r for r in result['scopes']}
        self.assertEqual(rows['label:ui'], dict(scope='label:ui', at_baseline=1, now=1, added=1, removed=1))
        self.assertEqual(rows['milestone:m'], dict(scope='milestone:m', at_baseline=1, now=2, added=1, removed=0))
        self.assertEqual(rows['release:v1'], dict(scope='release:v1', at_baseline=1, now=2, added=1, removed=0))
        self.assertNotIn('project', rows)  # 01.04 joined and left again
        ui = self.show('review-1', scope='label:ui')['scope']
        self.assertEqual((ui['added'], ui['removed']), (['01.02'], ['01.01']))
        release = self.show('review-1', scope='release:v1')['scope']
        self.assertEqual(release['added'], [{'task': '01.03'}])
        restore_task(self.root, '01.04')
        self.assertEqual(self.show('review-1', scope='project')['scope']['added'], ['01.04'])
        self.assertIn('notice', result)

    def test_retiring_never_alters_history_or_the_comparison(self):
        record_baseline(self.root, 'review-1')
        edit_task(self.root, '01.02', changes={'add_labels': ['ui']})
        before = self.state()
        compared = self.show('review-1')
        _, report = retire_baseline(self.root, 'review-1', reason='Superseded')
        after = self.state()
        self.assertEqual(after['scope_history'], before['scope_history'])
        self.assertEqual(report['baseline']['status'], 'retired')
        shown = self.show('review-1')
        self.assertEqual(shown['scopes'], compared['scopes'])
        self.assertEqual(shown['baseline']['position'], compared['baseline']['position'])
        self.assertEqual(shown['baseline']['retired']['reason'], 'Superseded')
        listed = baseline_status(Tracker(self.root))
        self.assertEqual(listed['baselines'], [])
        self.assertEqual([r['name'] for r in baseline_status(Tracker(self.root), include_retired=True)['baselines']],
                         ['review-1'])
        # Names are permanent; a retired name is not reused, and retiring twice is refused.
        self.refused(lambda: record_baseline(self.root, 'review-1'), 'conflict', 'baseline_exists')
        self.refused(lambda: retire_baseline(self.root, 'review-1'), 'conflict', 'already_retired')
        self.refused(lambda: retire_baseline(self.root, 'missing'), 'unknown_identity')
        with self.assertRaises(TaskError) as caught:
            self.show('missing')
        self.assertEqual(caught.exception.code, 'unknown_identity')

    def test_exact_retries_and_request_id_conflicts(self):
        _, first = record_baseline(self.root, 'review-1', note='Note', request_id='baseline:1')
        before = managed(self.root)
        _, again = record_baseline(self.root, 'review-1', note='Note', request_id='baseline:1')
        self.assertTrue(again['already_applied'])
        self.assertEqual(again['baseline']['operation_id'], first['baseline']['operation_id'])
        self.assertEqual(managed(self.root), before)
        self.refused(lambda: record_baseline(self.root, 'review-1', note='Other', request_id='baseline:1'),
                     'conflict', 'stale_retry')
        self.refused(lambda: record_baseline(self.root, 'review-2', note='Note', request_id='baseline:1'),
                     'conflict', 'stale_retry')
        self.refused(lambda: retire_baseline(self.root, 'review-1', request_id='baseline:1'), 'conflict', 'stale_retry')
        # Request IDs are project-wide, in both directions.
        note_task(self.root, '01.01', message='Observation', request_id='note:1')
        self.refused(lambda: record_baseline(self.root, 'review-2', request_id='note:1'), 'conflict',
                     'request_id_conflict')
        self.refused(lambda: note_task(self.root, '01.01', message='Other', request_id='baseline:1'), 'conflict')
        _, retired = retire_baseline(self.root, 'review-1', reason='Done', request_id='retire:1')
        _, again = retire_baseline(self.root, 'review-1', reason='Done', request_id='retire:1')
        self.assertTrue(again['already_applied'])
        self.assertEqual(again['baseline']['retired']['operation_id'], retired['baseline']['retired']['operation_id'])
        self.refused(lambda: retire_baseline(self.root, 'review-1', reason='Other', request_id='retire:1'),
                     'conflict', 'stale_retry')

    def test_preview_revision_and_stale_revision(self):
        before = managed(self.root)
        _, preview = record_baseline(self.root, 'review-1', note='Note', dry_run=True)
        self.assertEqual(managed(self.root), before)
        self.assertIsNone(preview['baseline']['operation_id'])
        self.assertTrue(preview['changed'])
        edit_task(self.root, '01.02', changes={'title': 'Changed meanwhile'})
        self.refused(lambda: record_baseline(self.root, 'review-1', note='Note',
                                             expected_revision=preview['revision']), 'conflict', 'stale_revision')
        _, preview = record_baseline(self.root, 'review-1', note='Note', dry_run=True)
        _, applied = record_baseline(self.root, 'review-1', note='Note', expected_revision=preview['revision'])
        self.assertEqual(applied['baseline']['position'], preview['baseline']['position'])
        _, preview = retire_baseline(self.root, 'review-1', dry_run=True)
        self.assertIsNone(self.state()['baselines'][0]['retired'])
        retire_baseline(self.root, 'review-1', expected_revision=preview['revision'])

    def test_interrupted_publication_recovers_by_exact_retry(self):
        for after in (False, True):
            with self.subTest(after=after):
                name = 'after' if after else 'before'
                def write(path, text):
                    if not after:
                        raise OSError('injected interruption')
                    atomic_write(path, text)
                    raise OSError('injected interruption')
                with mock.patch('queuetie.operations.atomic_write', side_effect=write), self.assertRaises(OSError):
                    record_baseline(self.root, name, request_id='key-' + name)
                recorded = [r['name'] for r in self.state().get('baselines', [])]
                self.assertEqual(name in recorded, after)
                _, report = record_baseline(self.root, name, request_id='key-' + name)
                self.assertEqual(report['already_applied'], after)
                self.assertEqual([r['name'] for r in self.state()['baselines']].count(name), 1)
                change_state(self.root, 'sync')
                self.cli('check', '--generated', '--strict-evidence')

    def test_unrecorded_changes_are_caught_up_before_the_position_is_pinned(self):
        path = self.root / 'TASKS.md'
        path.write_text(path.read_text().replace('"labels": ["ui"]', '"labels": ["core", "ui"]', 1))
        _, report = record_baseline(self.root, 'review-1')
        history = self.state()['scope_history']
        self.assertEqual(report['baseline']['position'], len(history['events']))
        self.assertEqual(history['events'][-1]['cause']['operation'], 'unattributed')
        self.assertEqual(self.show('review-1')['scopes'], [])

    def test_api_commands_and_snapshot_reads(self):
        project = Project(self.root)
        snapshot = project.capture()
        preview = project.command('record_baseline', dict(name='review-1', note='API'), dry_run=True)
        self.assertIsNone(preview.data['baseline']['operation_id'])
        edit_task(self.root, '01.02', changes={'title': 'Changed after capture'})
        with self.assertRaises(ApiError) as caught:
            project.command('record_baseline', dict(name='review-1'), expected_revision=snapshot.revision)
        self.assertEqual(caught.exception.reason, 'stale_revision')
        result = project.command('record_baseline', dict(name='review-1', note='API', request_id='api:1'),
                                 expected_revision=project.capture().revision)
        self.assertTrue(result.changed)
        listed = project.capture().baseline_status().data
        self.assertEqual([r['name'] for r in listed['baselines']], ['review-1'])
        shown = project.capture().baseline_status('review-1', scope='label:ui').data
        self.assertEqual(shown['scope']['at_baseline'], 1)
        retired = project.command('retire_baseline', dict(name='review-1', reason='Done'))
        self.assertEqual(retired.data['baseline']['status'], 'retired')

    def test_cli_commands(self):
        out = self.cli('baseline', 'record', 'review-1', '--note', 'Sprint 12', '--dry-run', '--json').stdout
        revision = json.loads(out)['data']['revision']
        self.cli('baseline', 'record', 'review-1', '--note', 'Sprint 12', '--expected-revision', revision,
                 '--request-id', 'cli:1')
        out = self.cli('baseline', 'record', 'review-1', '--note', 'Sprint 12', '--request-id', 'cli:1').stdout
        self.assertTrue(out.startswith('Already applied: review-1'))
        self.cli('edit', '01.02', '--add-labels', 'ui')
        out = self.cli('baseline', 'show', 'review-1').stdout
        self.assertIn('label:ui: 1 -> 2 (+1 -0)', out)
        data = json.loads(self.cli('baseline', 'show', 'review-1', '--scope', 'label:ui', '--json').stdout)['data']
        self.assertEqual(data['scope']['added'], ['01.02'])
        self.assertIn('review-1', self.cli('baseline', 'list').stdout)
        self.cli('baseline', 'retire', 'review-1', '--reason', 'Done')
        self.assertEqual(self.cli('baseline', 'list').stdout.strip(), 'No baselines.')
        self.assertIn('retired', self.cli('baseline', 'list', '--all').stdout)
        error = json.loads(self.cli('baseline', 'retire', 'review-1', '--json', expected=2).stderr)['error']
        self.assertEqual(error['code'], 'conflict')
        self.cli('baseline', 'record', 'Bad Name', expected=2)
        self.cli('baseline', 'show', 'review-1', '--scope', 'team:x', expected=2)
        self.cli('check', '--generated', '--strict-evidence')


class BaselineAdoptionTests(ProductCase):

    def test_recording_starts_history_for_a_project_without_it(self):
        initialize(self.root)
        add_task(self.root, '01.01', title='A', labels=['ui'])
        legacy_state(self.root)
        self.assertNotIn('scope_history', json.loads((self.root / 'task-state.json').read_text()))
        _, report = record_baseline(self.root, 'start')
        state = json.loads((self.root / 'task-state.json').read_text())
        self.assertEqual(state['schema'], 12)
        self.assertEqual(state['scope_history']['start']['membership']['label'], {'ui': ['01.01']})
        self.assertEqual(report['baseline']['position'], 0)
        self.assertEqual(baseline_status(Tracker(self.root))['baselines'][0]['name'], 'start')

    def test_unreconciled_legacy_records_refuse_without_writing(self):
        initialize(self.root)
        add_task(self.root, '01.01', title='A')
        add_task(self.root, '02.01', title='Idea', disposition='unplanned', reason='Capture')
        state = json.loads((self.root / 'task-state.json').read_text())
        from disposition_storage_support import as_schema
        (self.root / 'task-state.json').write_text(json.dumps(as_schema(state, 4)))
        before = managed(self.root)
        with self.assertRaises(TaskError) as caught:
            record_baseline(self.root, 'start')
        self.assertEqual(caught.exception.details['reason'], 'history_unavailable')
        self.assertEqual(managed(self.root), before)
        self.assertIsNone(baseline_status(Tracker(self.root))['history_id'])


class BaselineCorruptionTests(BaselineCase):

    def test_corruption_is_detected(self):
        record_baseline(self.root, 'review-1', request_id='key:1')
        note_task(self.root, '01.01', message='Observation', request_id='note:1')
        good = self.state()
        cases = {
            'unknown field': (lambda s: s['baselines'][0].update(extra=1), 'invalid review baseline fields'),
            'duplicate name': (lambda s: s['baselines'].append(dict(deepcopy(s['baselines'][0]),
                                                                   operation_id='f' * 32, request_id=None)),
                               'duplicate review baseline name'),
            'other history': (lambda s: s['baselines'][0].update(history_id='0' * 32), 'different scope history'),
            'future position': (lambda s: s['baselines'][0].update(position=10_000), 'invalid history position'),
            'bad timestamp': (lambda s: s['baselines'][0].update(recorded_at='today'), 'invalid timestamp'),
            'shared request ID': (lambda s: s['baselines'][0].update(request_id='note:1'), 'request ID'),
            'baselines without schema 12': (lambda s: s.update(schema=11), 'invalid task state fields'),
        }
        for name, (mutate, pattern) in cases.items():
            with self.subTest(name):
                state = deepcopy(good)
                mutate(state)
                (self.root / 'task-state.json').write_text(json.dumps(state))
                with self.assertRaisesRegex(TaskError, pattern):
                    Tracker(self.root)
        (self.root / 'task-state.json').write_text(json.dumps(good))
        Tracker(self.root)
