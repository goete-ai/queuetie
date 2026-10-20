"""All/any membership and current used-label counts share captured authority."""
from copy import deepcopy
import json

from disposition_storage_support import forbid_providers, managed
from queuetie.api import ApiError, Project
from queuetie.errors import TaskError
from queuetie.milestone_ops import change_milestone
from queuetie.operations import add_task, done_task, edit_task, initialize
from queuetie.release_ops import change_release
from queuetie.removal import remove_tasks
from queuetie.tracker import Tracker
from test_product import ProductCase


class LabelReportTests(ProductCase):
    def world(self):
        initialize(self.root, optional_groups=['90'])
        # A historical unit spelling can later be reused by live work. Do not
        # merge the archive's grouping with today's execution unit.
        add_task(self.root, '07.01', title='Archived work', unit='pair', labels=['a', 'b', 'archived'])
        done_task(self.root, '07.01', message='Archive acceptance remains recorded')
        remove_tasks(self.root, ['07.01'], allow_done=True)
        rows = [('09.01', ['z-blocker'], {}),
                ('01.01', ['a', 'b', 'Cafe\u0301'], dict(unit='pair')),
                ('01.02', ['a'], dict(unit='pair', requires=['09.01'])),
                ('01.03', ['b', 'CAFÉ'], {}),
                ('01.04', [], dict(parent='01.01')),
                ('08.01', ['b', 'café'], dict(disposition='unplanned')),
                ('08.02', ['a', 'b'], dict(disposition='rejected', reason='Outside current product')),
                ('90.01', ['a'], {}), ('G42.1', ['a', 'b'], {}), ('G43.1', ['a'], {})]
        for ident, labels, fields in rows:
            add_task(self.root, ident, title='Work '+ident, labels=labels, **fields)
        change_milestone(self.root, 'add', 'alpha', title='Alpha', items=['01.01', '01.02', '01.03'],
                         gate='G42.1', convert_gate=True)
        change_release(self.root, 'add', 'v1', title='Version one', gate='G43.1', convert_gate=True,
                       commitments=[{'milestone':'alpha'}], requires=['G42.1'])
        done_task(self.root, '01.03', message='Actual completed work')
        return Tracker(self.root)

    def ids(self, **filters):
        return [r['task'] for r in Tracker(self.root).inventory(**filters)['items']]

    def test_modes_normalization_empty_unknown_and_cross_category_intersection(self):
        self.world()
        self.assertEqual(self.ids(labels=['A', 'B']), self.ids(labels=['a', 'b'], label_mode='any'))
        self.assertEqual(self.ids(labels=['a', 'b'], label_mode='all'), ['01.01', '08.02', 'G42.1', '07.01'])
        self.assertEqual(self.ids(labels=['CAFÉ', 'Cafe\u0301', 'a'], label_mode='all'), ['01.01'])
        for mode in ('any', 'all'):
            self.assertEqual(self.ids(labels=[], label_mode=mode), self.ids())
            self.assertEqual(self.ids(labels=['unknown'], label_mode=mode), [])
        self.assertEqual(self.ids(labels=['unknown', 'a'], label_mode='all'), [])
        self.assertEqual(self.ids(labels=['unknown', 'a']), self.ids(labels=['a']))
        report = Tracker(self.root).inventory(labels=[' A ', 'a', 'B'], label_mode='all',
            groups=['01'], states=['pending'], dispositions=['planned'], min_priority=0, max_priority=100,
            search='WORK', has_model=False, limit=1)
        self.assertEqual([r['task'] for r in report['items']], ['01.01'])
        self.assertEqual(report['filters']['labels'], ['a', 'b'])
        self.assertEqual(report['filters']['label_mode'], 'all')
        self.assertEqual(self.ids(labels=['a'], label_mode='all', parents=['01.01']), [])

    def test_overlapping_groups_distinguish_gates_implementation_and_archive_units(self):
        tracker = self.world()
        report = tracker.label_status()
        self.assertEqual([g['label'] for g in report['groups']], ['a', 'archived', 'b', 'café', 'z-blocker'])
        self.assertEqual((report['total'], report['matched'], report['displayed']), (5, 5, 5))
        counts = report['matched_task_counts']
        self.assertEqual((counts['total'], counts['implementation'], counts['gates']), (11, 9, 2))
        self.assertEqual(counts['units'], dict(total=8, live=7, archived=1))
        self.assertEqual(counts['states'], dict(pending=9, done=1, removed=1))
        self.assertEqual(counts['dispositions'], dict(planned=9, unplanned=1, rejected=1))
        self.assertEqual(report['unlabelled'], 1)
        a = report['groups'][0]
        self.assertEqual(len(a['items']), len({r['task'] for r in a['items']}))
        self.assertEqual(a['counts']['total'], 7)
        self.assertEqual(a['counts']['units'], dict(total=4, live=3, archived=1))
        self.assertGreater(sum(g['counts']['total'] for g in report['groups']), counts['total'])
        self.assertIn('do not sum', report['counting_notice'])

    def test_scope_lifecycle_disposition_and_group_pagination_keep_prepage_totals(self):
        tracker = self.world()
        live = tracker.label_status(scope='live')
        self.assertEqual(live['task_counts']['total'], 10)
        self.assertNotIn('archived', [g['label'] for g in live['groups']])
        archive = tracker.label_status(scope='archived')
        self.assertEqual(archive['matched_task_counts']['states'], dict(pending=0, done=0, removed=1))
        self.assertEqual([g['label'] for g in archive['groups']], ['a', 'archived', 'b'])
        self.assertEqual(tracker.label_status(scope='live', states=['removed'])['matched'], 0)
        self.assertEqual(tracker.label_status(scope='archived', states=['done'])['matched'], 0)
        report = tracker.label_status(scope='live', dispositions=['unplanned'], labels=['b', 'café'], label_mode='all', limit=1)
        self.assertEqual((report['total'], report['matched'], report['displayed'], report['next_offset']), (4, 2, 1, 1))
        self.assertEqual(report['matched_task_counts']['total'], 1)
        self.assertEqual([r['task'] for r in report['groups'][0]['items']], ['08.01'])
        second = tracker.label_status(scope='live', dispositions=['unplanned'], limit=1, offset=1)
        self.assertEqual(second['groups'][0]['label'], 'café')
        empty = tracker.label_status(scope='live', dispositions=['unplanned'], offset=99)
        self.assertEqual(empty['groups'], [])
        self.assertEqual(empty['matched_task_counts'], report['matched_task_counts'])
        self.assertEqual((empty['matched'], empty['next_offset']), (2, None))

    def test_delivery_all_matching_keeps_unfiltered_scope_and_outside_blocker_paths(self):
        tracker = self.world()
        for call in (lambda **f:tracker.milestone_status('alpha', **f),
                     lambda **f:tracker.release_status('v1', **f), tracker.delivery_status):
            # 39.01: member/path rows are the explicit frontier level.
            report = call(labels=['a', 'b'], label_mode='all', limit=1, blocker_detail='frontier')
            self.assertEqual([r['task'] for r in report['members']], ['01.01'])
            external = next(r for r in report['blockers'] if r['task']=='09.01' and r['member']=='01.02')
            self.assertTrue(external['outside_filter'])
            self.assertEqual(report['pagination']['filters']['label_mode'], 'all')
            empty = call(labels=['unknown'], label_mode='all', offset=99, blocker_detail='frontier')
            self.assertEqual(empty['members'], [])
            self.assertEqual(report['counts'], empty['counts'])
            self.assertEqual([{k:v for k,v in b.items() if k != 'outside_filter'} for b in report['blockers']],
                             [{k:v for k,v in b.items() if k != 'outside_filter'} for b in empty['blockers']])
        grouped = tracker.label_status(labels=['a', 'b'], label_mode='all', limit=1, offset=99)
        self.assertEqual(grouped['groups'], [])
        self.assertTrue(any(b['task']=='09.01' and b['outside_filter'] for b in grouped['blockers']))

    def test_unplanned_and_rejected_registers_accept_explicit_all_mode(self):
        tracker = self.world()
        self.assertEqual([r['task'] for r in tracker.review(labels=['b', 'café'], label_mode='all')['items']], ['08.01'])
        self.assertEqual(tracker.review(labels=['a', 'b'], label_mode='all')['items'], [])
        self.assertEqual([r['task'] for r in tracker.rejected(labels=['a', 'b'], label_mode='all')['items']], ['08.02'])
        self.assertEqual(tracker.rejected(labels=['café', 'a'], label_mode='all')['items'], [])

    def test_supported_snapshot_queries_are_detached_captured_read_only_and_provider_free(self):
        tracker = self.world()
        before = managed(self.root)
        state = deepcopy((tracker.state, tracker.edges, tracker.milestone_membership))
        with forbid_providers():
            snapshot = Project(self.root).capture()
            report = snapshot.label_status(labels=['a', 'b'], label_mode='all', scope='live').data
            self.assertEqual(report, tracker.label_status(labels=['a', 'b'], label_mode='all', scope='live'))
            self.assertEqual(snapshot.inventory(label_mode='all', labels=['a', 'b']).data,
                             tracker.inventory(label_mode='all', labels=['a', 'b']))
        self.assertEqual(before, managed(self.root))
        self.assertEqual(state, (tracker.state, tracker.edges, tracker.milestone_membership))
        report['groups'].clear()
        frozen = snapshot.label_status().data
        self.assertTrue(snapshot.label_status().data['groups'])
        edit_task(self.root, '01.04', changes={'add_labels':['new-label']})
        self.assertEqual(frozen, snapshot.label_status().data)
        self.assertNotEqual(frozen, Project(self.root).capture().label_status().data)

    def test_completed_scope_history_and_graph_remain_unchanged_by_grouped_reads(self):
        self.world()
        for ident in ('09.01', '01.01', '01.02', 'G42.1', 'G43.1'):
            done_task(self.root, ident, message='Actual verified scope '+ident)
        tracker = Tracker(self.root)
        self.assertTrue(tracker.release_status('v1')['acceptance']['accepted'])
        before = managed(self.root)
        original = deepcopy((tracker.state, tracker.edges, tracker.milestone_membership,
                             tracker.release_status('v1')['acceptance_history']))
        for scope in ('live', 'all', 'archived'):
            tracker.label_status(scope=scope, states=['done', 'removed'], labels=['a'], label_mode='all')
        tracker.release_status('v1', labels=['a', 'b'], label_mode='all')
        self.assertEqual(before, managed(self.root))
        self.assertEqual(original, (tracker.state, tracker.edges, tracker.milestone_membership,
                                   tracker.release_status('v1')['acceptance_history']))

    def test_invalid_filter_intent_is_structured_and_writes_nothing(self):
        self.world(); before = managed(self.root); snapshot = Project(self.root).capture()
        for args in (dict(label_mode='either'), dict(label_mode=[]), dict(labels=['bad label']),
                     dict(labels='a'), dict(scope='archive'), dict(scope=[]), dict(limit=0),
                     dict(offset=True), dict(states=['ready']), dict(dispositions=['unknown']),
                     dict(unknown=True), dict(groups=['99']), dict(providers=['a'], has_model=False)):
            with self.subTest(args=args), self.assertRaises(ApiError) as caught:
                snapshot.label_status(**args)
            self.assertIn(caught.exception.code, ('invalid_arguments', 'unknown_identity'))
            self.assertEqual(caught.exception.publication, 'not-started')
        self.assertEqual(before, managed(self.root))

    def test_empty_catalogue_and_unlabelled_tasks_do_not_invent_registry_entries(self):
        initialize(self.root)
        self.assertEqual(Tracker(self.root).label_status()['groups'], [])
        add_task(self.root, '01.01', title='No classification')
        report = Tracker(self.root).label_status(label_mode='all', labels=[])
        self.assertEqual((report['total'], report['matched'], report['unlabelled']), (0, 0, 1))
        self.assertEqual(report['matched_task_counts']['total'], 1)
