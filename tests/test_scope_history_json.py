"""G38.1: the client-facing JSON of scope-history baselines and reports is stable.

Clients (queuetie-tui, queuetie-web) read these fields. Pin the documented
names so a change to them is deliberate; additions must be reflected here and
in docs/SCOPE-HISTORY.md.
"""
import json

from queuetie.baselines import record_baseline, retire_baseline
from queuetie.operations import add_task, done_task, edit_task, initialize
from queuetie.tracker import Tracker
from test_product import ProductCase

COUNT = {'tasks', 'gates'}
ENDS = {'members', 'committed', 'done'}
ROW = {'scope', 'since', 'until', 'added', 'removed', 'withdrawn', 'recommitted', 'completed', 'reopened'}
BASELINE = {'name', 'position', 'history_id', 'recorded_at', 'head', 'note', 'operation_id', 'request_id',
            'status', 'retired', 'events_since'}


class ScopeHistoryJSONTests(ProductCase):
    def setUp(self):
        super().setUp()
        initialize(self.root)
        add_task(self.root, '01.01', title='A', labels=['ui'])
        add_task(self.root, 'G42.1', title='Gate', labels=['ui'])
        record_baseline(self.root, 'review-1', note='Pinned')
        done_task(self.root, '01.01', message='Done.')
        edit_task(self.root, '01.01', changes={'add_labels': ['core']})

    def data(self, *args):
        return json.loads(self.cli('baseline', *args, '--json').stdout)['data']

    def test_report_fields(self):
        report = self.data('report', '--label', 'ui', '--label', 'core', '--identities', '--series')
        self.assertEqual(set(report), {'history_id', 'observation', 'interval', 'unrecorded_changes', 'scopes',
                                       'combined', 'notice', 'series'})
        self.assertEqual(set(report['observation']), {'position', 'recorded_at', 'head'})
        self.assertEqual(set(report['interval']), {'since', 'until', 'events'})
        self.assertEqual(set(report['interval']['since']), {'position', 'observation_start', 'recorded_at'})
        for row in report['scopes'] + [report['combined']]:
            self.assertEqual(set(row), ROW | {'completed_before_observation'})
            for end in ('since', 'until'):
                self.assertEqual(set(row[end]), ENDS)
                self.assertTrue(all(set(row[end][k]) == COUNT for k in ENDS))
            for measure in ('added', 'removed'):
                self.assertEqual(set(row[measure]), COUNT | {'identities', 'more', 'causes'})
            for measure in ('withdrawn', 'recommitted', 'reopened'):
                self.assertEqual(set(row[measure]), COUNT | {'identities', 'more'})
            self.assertEqual(set(row['completed']), COUNT | {'identities', 'more', 'cycles'})
        self.assertEqual(set(report['series']), {'history_begins', 'unit', 'note', 'scopes'})
        point = report['series']['scopes'][0]['points'][0]
        self.assertEqual(set(point), {'date', 'position', 'committed', 'done'})
        since = self.data('report', '--since', 'review-1', '--project')
        self.assertEqual(set(since['interval']['since']), {'position', 'baseline', 'recorded_at'})
        self.assertEqual(set(since['scopes'][0]), ROW)  # completed_before_observation only from the start
        self.assertEqual(set(since['scopes'][0]['added']), COUNT)  # counts only by default

    def test_baseline_fields(self):
        listed = self.data('list', '--all')
        self.assertEqual(set(listed), {'history_id', 'position', 'baselines'})
        self.assertEqual(set(listed['baselines'][0]), BASELINE)
        shown = self.data('show', 'review-1')
        self.assertEqual(set(shown), {'baseline', 'history_id', 'position', 'unrecorded_changes', 'notice', 'scopes'})
        self.assertEqual(set(shown['scopes'][0]), {'scope', 'at_baseline', 'now', 'added', 'removed'})
        scoped = self.data('show', 'review-1', '--scope', 'label:core')
        self.assertEqual(set(scoped['scope']), {'scope', 'at_baseline', 'now', 'added', 'removed'})
        _, retired = retire_baseline(self.root, 'review-1', reason='Held')
        self.assertEqual(set(retired), {'operation', 'action', 'result', 'dry_run', 'revision', 'changed',
                                        'already_applied', 'baseline', 'files'})
        self.assertEqual(set(retired['baseline']['retired']), {'operation_id', 'recorded_at', 'head', 'reason',
                                                               'request_id'})

    def test_existing_records_are_unchanged_by_history(self):
        """Scope history and baselines only add keys; earlier ledgers keep their exact records."""
        state = Tracker(self.root).state
        self.assertEqual(state['schema'], 12)
        cycle, = state['completions']['01.01']
        self.assertEqual(set(cycle), {'cycle', 'digest', 'recorded_at', 'head'})
        record_baseline(self.root, 'review-2')
        after = Tracker(self.root).state
        self.assertEqual({k: v for k, v in after.items() if k not in ('scope_history', 'baselines')},
                         {k: v for k, v in state.items() if k not in ('scope_history', 'baselines')})
