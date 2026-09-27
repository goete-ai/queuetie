"""24.04: commitment controls live graph and unit eligibility in every schema.

Legacy examples are deliberately captured source/state fixtures, not fabricated
schema-8 decisions. Managed transition examples use real publication APIs and
assert that successful completion remains a separate explicit operation.
"""
from __future__ import annotations

from copy import deepcopy
from datetime import date
import json
from unittest import mock

from queuetie.catalogue import serialize_metadata
from queuetie.disposition_operations import transition_tasks
from queuetie.errors import TaskError
from queuetie.operations import add_task, change_state, done_task, edit_task, initialize
from queuetie.sequence_ops import change_sequence
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker
from disposition_storage_support import forbid_providers
from test_product import ProductCase


def source(rows, sequences=None):
    lines = ['# Captured graph fixture', '']
    for row in rows:
        ident = row['id']
        metadata = dict(requires=[], after=[], priority=100, unit=None)
        metadata.update({key:deepcopy(value) for key,value in row.items()
                         if key not in {'id','done','title'}})
        lines += [f'<a id="todo-{ident.lower().replace(".", "-")}"></a>', '',
                  f'- [{"x" if row.get("done") else " "}] **{ident} — {row.get("title",ident)}**', '',
                  '<!-- task: ' + serialize_metadata(metadata) + ' -->', '', 'Keep captured prose.  ', '']
    for name, items in (sequences or {}).items():
        lines += [f'## Sequence {name} — Captured delivery', '',
                  '<!-- sequence: ' + json.dumps({'items':items}) + ' -->', '']
    return '\n'.join(lines) + '\n'


def state_for(schema):
    value = dict(schema=schema,current=None,deferrals={},selections=[])
    if schema >= 3: value.update(removed={},pending_removal=None)
    if schema >= 4: value.update(completions={},pending_completion=None)
    if schema >= 5: value.update(lifecycle=[],pending_lifecycle=None)
    if schema >= 6: value.update(deferral_events=[])
    if schema >= 7: value.update(notes=[])
    if schema >= 8: value.update(planning_events=[],pending_planning=None)
    return value


class DispositionGraphTests(ProductCase):
    def setUp(self):
        super().setUp()
        self.base = initialize(self.root)

    def captured(self, rows, *, sequences=None, schema=2, state=None, optional=(), included=False):
        return Tracker(self.root, config=self.base.config,
                       policy=({'schema':1,'optional_groups':list(optional)},None),
                       catalogue_text=source(rows,sequences), state=state_for(schema) if state is None else state,
                       include_optional=included, _head=None, _today=date(2032,1,1))

    def test_every_legacy_schema_excludes_offplan_without_upgrading_or_inventing_history(self):
        rows = [dict(id='01.01',disposition='unplanned',priority=0),
                dict(id='01.02',disposition='rejected',priority=0),dict(id='02.01',priority=100000)]
        files = self.files()
        for schema in range(2,8):
            with self.subTest(schema=schema),forbid_providers():
                tracker = self.captured(rows,schema=schema)
                state = deepcopy(tracker.state)
                self.assertEqual(tracker.pending_units(),{'02.01':['02.01']})
                self.assertEqual([row['tasks'] for row in tracker.ready_units()],[['02.01']])
                self.assertIsNone(tracker.active())
                self.assertFalse(tracker.planned('01.01'))
                self.assertTrue(tracker.enabled('01.01'))
                self.assertEqual(tracker.state,state)
                self.assertEqual(tracker.state['schema'],schema)
                self.assertNotIn('planning_events',tracker.state)
                self.assertEqual(tracker.tasks['01.01'].disposition,'unplanned')
        self.assertEqual(self.files(),files)

    def test_optional_inclusion_cannot_make_offplan_joint_unit_executable(self):
        rows = [dict(id='99.01',unit='review-pair',disposition='unplanned',priority=0),
                dict(id='99.02',unit='review-pair',disposition='unplanned',requires=['99.01']),
                dict(id='99.03',disposition='rejected'),dict(id='99.04')]
        for included in (False,True):
            with self.subTest(included=included):
                tracker = self.captured(rows,optional=['99'],included=included)
                self.assertEqual(tracker.pending_units(),{'99.04':['99.04']} if included else {})
                self.assertEqual(tracker.units['unit:review-pair'],['99.01','99.02'])
                self.assertEqual(tracker.edges['99.02'],{})
                self.assertEqual(tracker.tasks['99.02'].metadata['requires'],['99.01'])
                self.assertEqual(tracker.enabled('99.01'),included)

    def test_legacy_selected_offplan_identity_is_retained_but_never_active(self):
        for schema in range(2,8):
            state = state_for(schema)
            selected = dict(task='01.01',reason='Captured earlier focus',at_commit=None)
            state.update(current=deepcopy(selected),selections=[deepcopy(selected)])
            tracker = self.captured([dict(id='01.01',disposition='unplanned'),dict(id='02.01')],state=state)
            before = deepcopy(tracker.state)
            self.assertIsNone(tracker.active())
            self.assertEqual(tracker.pending_units(),{'02.01':['02.01']})
            self.assertEqual(tracker.state,before)
            self.assertEqual(tracker.state['current'],selected)
            self.assertEqual(tracker.state['selections'],[selected])

    def test_legacy_stored_holds_never_enter_unit_deferrals_or_expiry_evaluation(self):
        holds = [dict(mode='indefinite',reason='Captured wait',at_commit=None,history=[]),
                 dict(mode='date',until='2000-01-01',timezone='UTC',reason='Expired capture',at_commit=None,history=[]),
                 dict(mode='date',until='2099-01-01',timezone='UTC',reason='Future capture',at_commit=None,history=[]),
                 dict(mode='commits',for_commits=1,reason='Captured commit wait',at_commit='a'*40,history=[])]
        rows = [dict(id='01.01',disposition='unplanned'),dict(id='02.01')]
        for hold in holds:
            with self.subTest(mode=hold['mode'],until=hold.get('until')):
                state = state_for(7)
                state['deferrals']['01.01'] = deepcopy(hold)
                tracker = self.captured(rows,state=state)
                before = deepcopy(tracker.state)
                with mock.patch.object(tracker,'deferral',side_effect=lambda ident: self.fail('off-plan wait evaluated')
                                       if ident == '01.01' else None):
                    self.assertEqual(tracker.unit_deferrals('01.01'),[])
                    self.assertEqual([row['tasks'] for row in tracker.ready_units()],[['02.01']])
                self.assertEqual(tracker.state,before)
        for schema in range(2,6):
            state = state_for(schema)
            state['deferrals']['01.01'] = dict(for_commits=3,reason='Legacy untagged wait',at_commit='b'*40,history=[])
            tracker = self.captured(rows,state=state)
            with mock.patch.object(tracker,'deferral',side_effect=AssertionError('legacy off-plan wait evaluated')):
                self.assertEqual(tracker.unit_deferrals('01.01'),[])

    def test_legacy_completed_offplan_capture_is_retained_without_becoming_delivery_scope(self):
        tracker = self.captured([dict(id='01.01',disposition='rejected',done=True),dict(id='G01.1')],schema=7)
        self.assertTrue(tracker.tasks['01.01'].done)
        self.assertEqual(tracker.edges['G01.1'],{})
        self.assertEqual(tracker.pending_units(),{'G01.1':['G01.1']})
        self.assertFalse(tracker.tasks['G01.1'].done)

    def test_gate_scope_excludes_offplan_but_preserves_final_gate_prerequisites(self):
        rows = [dict(id='01.01',disposition='unplanned'),dict(id='01.02',disposition='rejected'),
                dict(id='01.03'),dict(id='G01.1'),dict(id='G01.2')]
        for schema in range(2,8):
            tracker = self.captured(rows,schema=schema)
            self.assertEqual(tracker.edges['G01.1'],{'01.03':['group implementation']})
            self.assertEqual(tracker.edges['G01.2'],{'01.03':['group implementation'],'G01.1':['final group gate']})
            self.assertEqual(tracker.blockers('G01.2'),[
                {'task':'01.03','kinds':['group implementation']},
                {'task':'G01.1','kinds':['final group gate']}])

    def test_parent_links_do_not_inherit_commitment_or_execution_dependencies(self):
        rows = [dict(id='01.01',disposition='unplanned'),dict(id='01.01.1',parent='01.01'),dict(id='G01.1')]
        tracker = self.captured(rows)
        self.assertEqual(tracker.parents['01.01.1'],'01.01')
        self.assertEqual(tracker.edges['01.01.1'],{})
        self.assertEqual(tracker.edges['G01.1'],{'01.01.1':['group implementation']})
        self.assertEqual([row['tasks'] for row in tracker.ready_units()],[['01.01.1']])

    def test_incoming_requires_after_and_explicit_gate_links_to_offplan_fail_every_legacy_schema(self):
        for schema in range(2,8):
            for field in ('requires','after'):
                for owner in ('01.02','G02.1'):
                    with self.subTest(schema=schema,field=field,owner=owner), self.assertRaises(TaskError) as caught:
                        self.captured([dict(id='01.01',disposition='rejected'),dict(id=owner,**{field:['01.01']})],schema=schema)
                    self.assertEqual(caught.exception.code,'unmet_prerequisites')

    def test_dormant_raw_cycles_and_optional_edges_are_retained_but_not_activated(self):
        rows = [dict(id='01.01',disposition='unplanned',requires=['01.02','99.01']),
                dict(id='01.02',disposition='unplanned',after=['01.01']),dict(id='99.01')]
        tracker = self.captured(rows,optional=['99'])
        self.assertEqual(tracker.edges,{'01.01':{},'01.02':{},'99.01':{}})
        self.assertEqual(tracker.pending_units(),{})
        self.assertEqual(tracker.tasks['01.01'].metadata['requires'],['01.02','99.01'])
        self.assertEqual(tracker.tasks['01.02'].metadata['after'],['01.01'])
        with self.assertRaisesRegex(TaskError,'unknown dependency'):
            self.captured([dict(id='01.01',disposition='unplanned',requires=['03.99'])])

    def test_mixed_units_and_offplan_gate_objects_are_invalid_in_all_schemas(self):
        for schema in range(2,9):
            for rows, message in (([dict(id='01.01',unit='pair',disposition='unplanned'),dict(id='01.02',unit='pair')],'mixed planning'),
                                  ([dict(id='G01.1',disposition='unplanned')],'gates must remain planned')):
                with self.subTest(schema=schema,rows=rows),self.assertRaisesRegex(TaskError,message):
                    self.captured(rows,schema=schema)

    def test_retained_offplan_sequence_membership_fails_without_implicit_detach(self):
        rows = [dict(id='01.01'),dict(id='01.02',disposition='unplanned'),dict(id='01.03')]
        for schema in range(2,9):
            for members in (['01.02'],['01.01','01.02','01.03']):
                with self.subTest(schema=schema,members=members),self.assertRaisesRegex(TaskError,'cannot remain in delivery sequence'):
                    self.captured(rows,sequences={'delivery':members},schema=schema)

    def test_explicit_native_withdrawal_detaches_once_and_keeps_empty_gate_pending(self):
        add_task(self.root,'01.01',title='Retained idea')
        add_task(self.root,'G01.1',title='Explicit acceptance')
        change_sequence(self.root,'add','delivery',title='Delivery',items=['01.01','G01.1'])
        before = Tracker(self.root)
        with self.assertRaises(TaskError):
            transition_tasks(self.root,['01.01'],'rejected',reason='Out of scope')
        self.assertEqual(Tracker(self.root).catalogue_text,before.catalogue_text)
        after, _ = transition_tasks(self.root,['01.01'],'rejected',reason='Out of scope',
            actions={'detach':['01.01'],'acknowledge_gates':['G01.1']})
        self.assertEqual(after.sequences['delivery'].items,('G01.1',))
        self.assertEqual(after.edges['G01.1'],{})
        self.assertFalse(after.tasks['G01.1'].done)
        self.assertEqual([row['tasks'] for row in after.ready_units()],[['G01.1']])
        self.assertEqual(after.config.done.read_bytes(),before.file_bytes('done'))
        done_task(self.root,'G01.1',message='Accept current explicitly reduced scope')
        final = Tracker(self.root)
        self.assertTrue(final.tasks['G01.1'].done)
        self.assertFalse(final.tasks['01.01'].done)
        self.assertNotIn('01.01',final.state['completions'])
        self.assertIn('G01.1',final.state['completions'])

    def test_fully_withdrawn_sequence_is_empty_without_any_successful_completion(self):
        add_task(self.root,'01.01',title='Retained idea')
        change_sequence(self.root,'add','delivery',title='Delivery',items=['01.01'])
        before = Tracker(self.root).file_bytes('done')
        tracker, _ = transition_tasks(self.root,['01.01'],'unplanned',reason='Await review',actions={'detach':['01.01']})
        self.assertEqual(tracker.sequence_status('delivery')['status'],'empty')
        self.assertEqual(tracker.pending_units(),{})
        self.assertEqual(tracker.ready_units(),[])
        self.assertEqual(tracker.state['completions'],{})
        self.assertEqual(tracker.config.done.read_bytes(),before)

    def test_whole_unit_withdrawal_preserves_association_and_atomic_diamond_relationships(self):
        for ident, requires in (('01.01',[]),('01.02',['01.01']),('01.03',['01.01']),('01.04',['01.02','01.03'])):
            add_task(self.root,ident,title=ident,requires=requires)
        edit_task(self.root,'01.02',also=['01.03'],changes={'unit':'branch-pair'})
        before = Tracker(self.root)
        for targets in (['01.01'],['01.01','01.02'],['01.01','01.02','01.03']):
            with self.assertRaises(TaskError):
                transition_tasks(self.root,targets,'unplanned',reason='Review complete diamond')
            self.assertEqual(Tracker(self.root).catalogue_text,before.catalogue_text)
        tracker, _ = transition_tasks(self.root,list(before.tasks),'unplanned',reason='Review complete diamond')
        self.assertEqual(tracker.pending_units(),{})
        self.assertEqual(tracker.units['unit:branch-pair'],['01.02','01.03'])
        for ident, task in before.tasks.items():
            self.assertEqual(tracker.tasks[ident].metadata['requires'],task.metadata['requires'])
            self.assertEqual(tracker.edges[ident],{})

    def test_fresh_commitment_rejects_reactivation_of_retained_dormant_cycle(self):
        add_task(self.root,'01.01',title='First')
        add_task(self.root,'01.02',title='Second',requires=['01.01'])
        transition_tasks(self.root,['01.01','01.02'],'unplanned',reason='Review both')
        edit_task(self.root,'01.01',changes={'requires':['01.02']})
        tracker = Tracker(self.root)
        self.assertEqual(tracker.edges,{'01.01':{},'01.02':{}})
        before = self.files()
        with self.assertRaisesRegex(TaskError,'dependency cycle'):
            transition_tasks(self.root,['01.01','01.02'],'planned',reason='Reconsider both',
                             placement={'01.01':'group-only','01.02':'group-only'})
        self.assertEqual(self.files(),before)

    def test_all_planned_graph_and_unit_results_match_fixed_original_expectations(self):
        rows = [dict(id='01.01',done=True),dict(id='01.02',unit='pair',requires=['01.01']),
                dict(id='01.03',unit='pair',requires=['01.02'],done=True),dict(id='G01.1'),
                dict(id='G01.2',after=['G01.1']),dict(id='02.01',requires=['G01']),dict(id='02.02'),
                dict(id='G02.1'),dict(id='99.01')]
        expected = {'01.01':{},'01.02':{'01.01':['requires']},'01.03':{'01.02':['requires']},
                    'G01.1':{'01.01':['group implementation'],'01.02':['group implementation'],'01.03':['group implementation']},
                    'G01.2':{'G01.1':['after','final group gate'],'01.01':['group implementation'],
                              '01.02':['group implementation'],'01.03':['group implementation']},
                    '02.01':{'G01.1':['requires'],'G01.2':['requires'],'01.01':['sequence delivery']},
                    '02.02':{'02.01':['sequence delivery']},
                    'G02.1':{'02.01':['group implementation'],'02.02':['group implementation','sequence delivery']},'99.01':{}}
        pending = {'unit:pair':['01.02'],'G01.1':['G01.1'],'G01.2':['G01.2'],
                   '02.01':['02.01'],'02.02':['02.02'],'G02.1':['G02.1']}
        for schema in range(2,9):
            for included in (False,True):
                with self.subTest(schema=schema,included=included):
                    tracker = self.captured(rows,schema=schema,optional=['99'],included=included,
                                           sequences={'delivery':['01.01','02.01','02.02','G02.1']})
                    self.assertEqual(tracker.edges,expected)
                    self.assertEqual(tracker.pending_units(),dict(pending,**{'99.01':['99.01']}) if included else pending)
                    self.assertEqual([r['tasks'] for r in tracker.ready_units()],[['01.02'],['99.01']] if included else [['01.02']])

    def test_all_planned_legacy_optional_dependency_keeps_existing_error_code(self):
        for schema in range(2,9):
            with self.subTest(schema=schema),self.assertRaises(TaskError) as caught:
                self.captured([dict(id='01.01',requires=['99.01']),dict(id='99.01')],schema=schema,optional=['99'])
            self.assertEqual(caught.exception.code,'invalid_data' if schema < 8 else 'unmet_prerequisites')

    def test_schema8_missing_decision_history_is_still_invalid_not_imported(self):
        before = self.files()
        with self.assertRaisesRegex(TaskError,'no recorded planning decision'):
            self.captured([dict(id='01.01',disposition='unplanned')],schema=8)
        self.assertEqual(self.files(),before)
