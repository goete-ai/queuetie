"""24.05 native inspection projections, composed filters and bounded hydration."""
from __future__ import annotations

from copy import deepcopy
import json
from unittest import mock

from queuetie.disposition_operations import transition_tasks
from queuetie.errors import TaskError
from queuetie.operations import add_task, done_task, edit_task, initialize
from queuetie.removal import remove_tasks
from queuetie.sequence_ops import change_sequence
from queuetie.tracker import Tracker
from disposition_storage_support import forbid_providers, managed
from test_product import ProductCase


EMPTY_MEMBERSHIP = {'group_gates': [], 'sequence': None}
PAIR = {'provider': 'missing-provider', 'spec': '  café\u0301\r\nExact raw request 🧠  '}
REASON = 'Review café\u0301\r\nRetain \u202e rationale.'


class DispositionInspectionTests(ProductCase):
    def setUp(self):
        super().setUp()
        with forbid_providers():
            initialize(self.root, optional_groups=['90'])
            add_task(self.root, '01.01', title='Organizational parent', aliases=['root'])
            add_task(self.root, '01.02', title='Review café', parent='root', aliases=['idea'],
                     labels=['review', 'common'], model_override=PAIR, priority=1)
            add_task(self.root, '01.03', title='Rejected alternative', parent='root', labels=['review', 'common'],
                     model_override={'provider':'other-provider','spec':'Other exact request'}, priority=2)
            add_task(self.root, '01.02.1', title='Planned child of review', parent='idea', labels=['common'])
            add_task(self.root, 'G01.1', title='Current scope acceptance')
            add_task(self.root, '90.01', title='Optional review', parent='root', labels=['common'], model_override=PAIR)
            add_task(self.root, '90.02', title='Optional planned')
            add_task(self.root, '02.01', title='Actual completed work')
            add_task(self.root, '03.01', title='Archived rejection', aliases=['old-alternative'], model_override=PAIR)
            done_task(self.root, '02.01', message='Actual retained completion evidence.')
            transition_tasks(self.root, ['idea'], 'unplanned', reason=REASON,
                             actions={'acknowledge_gates':['G01.1']})
            transition_tasks(self.root, ['01.03'], 'rejected', reason='Do not implement this alternative.',
                             actions={'acknowledge_gates':['G01.1']})
            transition_tasks(self.root, ['90.01'], 'unplanned', reason='Review optional proposal.')
            transition_tasks(self.root, ['03.01'], 'rejected', reason='Preserved archival decision.')
            remove_tasks(self.root, ['03.01'])
            change_sequence(self.root, 'add', 'delivery', title='Delivery', items=['01.02.1','G01.1'])

    def test_normal_detail_context_tree_and_dependencies_expose_separate_axes(self):
        tracker = Tracker(self.root)
        direct = tracker.status('idea')
        rows = [direct, tracker._task_detail('01.02'), tracker.status('idea',context=True),
                next(r for r in tracker.tree()['items'] if r['task']=='01.02'),
                tracker.status('idea',dependencies=True)]
        for row in rows:
            with self.subTest(keys=sorted(row)):
                self.assertEqual(row['disposition'],'unplanned')
                self.assertEqual(row['state'],'pending')
                self.assertFalse(row['complete'])
                self.assertTrue(row['enabled'])
                self.assertFalse(row['selectable'])
                self.assertFalse(row['prerequisite_ready'])
                self.assertEqual(row['planning_decision']['reason'],REASON)
                self.assertFalse(row['planning_decision']['completion_evidence'])
                self.assertEqual(row['delivery_membership'],EMPTY_MEMBERSHIP)
                self.assertEqual(row['parent'],'01.01')
                self.assertEqual(row['model_override'],PAIR)
        context = tracker.status('idea',context=True)
        self.assertEqual(context['members'][0]['metadata'],direct['metadata'])
        self.assertEqual(context['members'][0]['planning_decision'],direct['planning_decision'])
        self.assertEqual(context['children'],['01.02.1'])

    def test_delivery_membership_tracks_effective_group_and_sequence_without_parent_inheritance(self):
        tracker = Tracker(self.root)
        child = tracker.status('01.02.1')
        self.assertEqual(child['disposition'],'planned')
        self.assertEqual(child['parent'],'01.02')
        self.assertEqual(child['delivery_membership'],
                         {'group_gates':['G01.1'],'sequence':{'sequence':'delivery','position':0}})
        self.assertEqual(tracker.status('01.01')['delivery_membership'],{'group_gates':['G01.1'],'sequence':None})
        self.assertEqual(tracker.status('01.02')['delivery_membership'],EMPTY_MEMBERSHIP)
        self.assertEqual(tracker.status('01.03')['delivery_membership'],EMPTY_MEMBERSHIP)
        self.assertEqual(tracker.status('old-alternative')['delivery_membership'],EMPTY_MEMBERSHIP)
        gate = tracker.status('G01.1')
        self.assertEqual(gate['delivery_membership'],
                         {'group_gates':[],'sequence':{'sequence':'delivery','position':1}})
        self.assertEqual([e['task'] for e in gate['dependencies']],['01.01','01.02.1'])

    def test_sequence_members_and_nested_gate_context_have_disposition_and_unknown_rationale(self):
        tracker = Tracker(self.root)
        report = tracker.sequence_status('delivery')
        self.assertEqual(report['disposition_counts'],{'planned':2,'unplanned':0,'rejected':0})
        self.assertEqual(report['closure']['disposition'],'planned')
        self.assertIsNone(report['closure']['planning_decision'])
        for row in report['members']:
            self.assertEqual(row['disposition'],'planned')
            self.assertIsNone(row['planning_decision'])
        context = tracker.status('01.02.1',context=True)
        self.assertEqual(context['sequence_context']['gate']['disposition'],'planned')
        self.assertIsNone(context['sequence_context']['gate']['planning_decision'])
        self.assertEqual(context['sequence_context']['gate']['task'],'G01.1')

    def test_inventory_global_and_matched_counts_are_independent_of_page_optional_policy(self):
        expected = {'planned':5,'unplanned':2,'rejected':1}
        for included in (False,True):
            tracker = Tracker(self.root,include_optional=included)
            report = tracker.inventory(dispositions=['unplanned','rejected'],limit=1,offset=1)
            self.assertEqual(report['disposition_counts'],expected)
            self.assertEqual(report['removed_disposition_counts'],{'planned':0,'unplanned':0,'rejected':1})
            self.assertEqual(report['matched_disposition_counts'],{'planned':0,'unplanned':2,'rejected':1})
            self.assertEqual(report['matched_removed_disposition_counts'],{'planned':0,'unplanned':0,'rejected':1})
            self.assertEqual((report['total'],report['matched'],report['displayed'],report['next_offset']),(9,4,1,2))
            empty = tracker.inventory(dispositions=['unplanned'],offset=99,limit=2)
            self.assertEqual(empty['displayed'],0)
            self.assertEqual(empty['matched'],2)
            self.assertEqual(empty['disposition_counts'],expected)
            self.assertEqual(empty['matched_disposition_counts'],{'planned':0,'unplanned':2,'rejected':0})

    def test_dispositions_and_parents_are_or_within_and_across_categories(self):
        tracker = Tracker(self.root)
        report = tracker.inventory(dispositions=['rejected','unplanned','unplanned'],parents=['root','01.01'],
                                   providers=['missing-provider'],labels=['REVIEW'],states=['pending'],
                                   search='café',min_priority=0,max_priority=1)
        self.assertEqual([r['task'] for r in report['items']],['01.02'])
        self.assertEqual(report['filters']['parents'],['01.01'])
        self.assertEqual(report['filters']['dispositions'],['rejected','unplanned'])
        report = tracker.inventory(parents=['root','idea'],states=['pending'],sort='id')
        self.assertEqual([r['task'] for r in report['items']],['01.02','01.02.1','01.03','90.01'])
        self.assertNotIn('01.01',[r['task'] for r in report['items']])
        immediate = tracker.inventory(parents=['root'])
        self.assertNotIn('01.02.1',[r['task'] for r in immediate['items']])

    def test_filter_shape_errors_are_strict_and_known_childless_parent_matches_empty(self):
        tracker = Tracker(self.root)
        before = managed(self.root)
        for field, values in (('dispositions','unplanned'),('dispositions',['Unplanned']),('dispositions',[None]),
                              ('parents','root'),('parents',[None]),('parents',[False])):
            with self.subTest(field=field,values=values),self.assertRaises(TaskError) as caught:
                tracker.inventory(**{field:values})
            self.assertEqual(caught.exception.code,'invalid_arguments')
        for parents in (['01.999'],['unknown-parent']):
            with self.assertRaises(TaskError) as caught:
                tracker.inventory(parents=parents,search='missing',offset=999)
            self.assertEqual(caught.exception.code,'unknown_identity')
        self.assertEqual(tracker.inventory(parents=['old-alternative'])['matched'],0)
        self.assertEqual(managed(self.root),before)

    def test_filtered_sorting_and_pagination_are_stable_with_complete_counts(self):
        tracker = Tracker(self.root)
        for sort in ('catalogue','id','title','priority'):
            options = dict(dispositions=['unplanned','rejected'],sort=sort)
            whole = tracker.inventory(**options)
            rows = []
            for offset in range(whole['matched']):
                page = tracker.inventory(**options,offset=offset,limit=1)
                rows += page['items']
                for field in ('disposition_counts','removed_disposition_counts','matched_disposition_counts','matched_removed_disposition_counts'):
                    self.assertEqual(page[field],whole[field])
            self.assertEqual(rows,whole['items'])

    def test_raw_dormant_relationships_remain_inspectable_without_effective_dependencies(self):
        edit_task(self.root,'idea',changes={'requires':['02.01'],'after':['90.02']})
        tracker = Tracker(self.root)
        report = tracker.status('idea',dependencies=True)
        self.assertEqual(report['metadata']['requires'],['02.01'])
        self.assertEqual(report['metadata']['after'],['90.02'])
        self.assertEqual(report['prerequisites'],[])
        self.assertEqual(report['dependants'],[])
        self.assertEqual(report['hypothetical_completion']['tasks'],[])
        self.assertFalse(report['hypothetical_completion']['allowed_now'])
        self.assertEqual(report['planning_decision']['reason'],REASON)

    def test_dependency_dependant_and_conditional_unit_rows_have_explicit_disposition(self):
        add_task(self.root,'04.01',title='Conditional dependant',requires=['01.01'])
        report = Tracker(self.root).status('01.01',dependencies=True)
        self.assertTrue(report['dependants'])
        for row in report['dependants']:
            self.assertEqual(row['disposition'],'planned')
            self.assertIn('planning_decision',row)
            self.assertIn('delivery_membership',row)
        newly_ready = report['hypothetical_completion']['newly_prerequisite_ready_units']
        conditional = next(row for row in newly_ready if row['unit']=='04.01')
        self.assertEqual(conditional['disposition'],'planned')
        self.assertEqual(conditional['tasks'],['04.01'])

    def test_inspection_is_provider_free_readonly_detached_and_does_not_change_forecast(self):
        tracker = Tracker(self.root)
        before = managed(self.root)
        state, edges = deepcopy(tracker.state),deepcopy(tracker.edges)
        forecast = tracker.plan(20)
        with forbid_providers():
            rows = [tracker.status('idea'),tracker.status('idea',context=True),
                    tracker.status('idea',dependencies=True),tracker.tree('idea')['items'][0],
                    tracker.inventory(dispositions=['unplanned'],parents=['root'])['items'][0]]
            for row in rows:
                row['planning_decision']['reason'] = 'Locally changed'
                row['delivery_membership']['group_gates'].append('G99.9')
                if 'metadata' in row:
                    row['metadata']['requires'].append('99.99')
            sequence = tracker.sequence_status('delivery')
            sequence['members'][0]['delivery_membership']['sequence']['position'] = 99
            self.assertEqual(tracker.status('idea')['planning_decision']['reason'],REASON)
            self.assertEqual(tracker.status('01.02.1')['delivery_membership']['sequence']['position'],0)
            self.assertEqual(tracker.plan(20),forecast)
        self.assertEqual(tracker.state,state)
        self.assertEqual(tracker.edges,edges)
        self.assertEqual(managed(self.root),before)

    def test_decision_index_is_built_once_and_only_page_records_are_hydrated(self):
        import queuetie.disposition_inspection as decisions
        import queuetie.inventory as inventory_module
        tracker = Tracker(self.root)
        with mock.patch.object(decisions,'planning_index',wraps=decisions.planning_index) as index, \
                mock.patch.object(inventory_module,'item_record',wraps=inventory_module.item_record) as hydrate:
            report = tracker.inventory(dispositions=['unplanned'],limit=1)
            self.assertEqual(report['displayed'],1)
            self.assertEqual(hydrate.call_count,1)
            self.assertEqual(index.call_count,1)
            tracker.inventory(limit=2)
            tracker.tree()
            tracker.status('idea',context=True)
            tracker.status('idea',dependencies=True)
            self.assertEqual(index.call_count,1)

    def test_lazily_inspected_captured_snapshot_does_not_follow_later_planning(self):
        tracker = Tracker(self.root)
        transition_tasks(self.root,['idea'],'rejected',reason='Later decision.')
        self.assertEqual(tracker.status('idea')['disposition'],'unplanned')
        self.assertEqual(tracker.status('idea')['planning_decision']['reason'],REASON)
        self.assertEqual(tracker.inventory()['disposition_counts'],{'planned':5,'unplanned':2,'rejected':1})
        self.assertEqual(Tracker(self.root).status('idea')['planning_decision']['reason'],'Later decision.')

    def test_legacy_planned_and_actual_completed_work_have_no_invented_planning_reason(self):
        tracker = Tracker(self.root)
        for ident in ('01.01','02.01','G01.1'):
            row = tracker.status(ident)
            self.assertEqual(row['disposition'],'planned')
            self.assertIsNone(row['planning_decision'])
        completed = tracker.status('02.01')
        self.assertTrue(completed['complete'])
        self.assertEqual(completed['state'],'done')
        self.assertFalse(completed['selectable'])
        self.assertEqual(json.loads(json.dumps(tracker.status('idea'),ensure_ascii=True))['planning_decision']['reason'],REASON)
