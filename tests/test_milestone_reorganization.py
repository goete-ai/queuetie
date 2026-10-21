"""One native proposal for delivery ownership, obligations and corrections."""
from copy import deepcopy
from pathlib import Path
import tempfile

from queuetie.errors import TaskError
from queuetie.journal import read_journal
from queuetie.milestone_ops import change_milestone
from queuetie.milestone_reorganization import reorganize_milestones
from queuetie.operations import add_task, change_state, done_task, edit_task, initialize
from queuetie.sequence_ops import change_sequence
from queuetie.tracker import Tracker
from queuetie.validation import check_project
from disposition_storage_support import managed, forbid_providers
from test_product import ProductCase


def request(delivery, **kwargs):
    return dict(targets=[], source={}, destination=None, position=None,
                delivery=delivery, reason='Review the exact delivery correction.', **kwargs)


def decision(gate, task, owner):
    return dict(gate=gate, prerequisite=task, destination={'milestone': owner})


class MilestoneReorganizationTests(ProductCase):
    def world(self, *, complete=False, paths=None):
        initialize(self.root, paths=paths)
        for ident in ('01.01', '01.02', '02.01', 'G42.1', 'G43.1', 'G44.1', '04.01', '09.01'):
            add_task(self.root, ident, title='Preserved café ' + ident, description='Preserved prose.  \n\n雪',
                     requires={'G44.1': ['G42.1'], '04.01': ['G44.1']}.get(ident, []),
                     aliases=['alias-' + ident])
        change_milestone(self.root, 'add', 'red', title='Red', items=['01.01', '01.02'], gate='G42.1', convert_gate=True)
        change_milestone(self.root, 'add', 'blue', title='Blue', items=['02.01'], gate='G43.1', convert_gate=True)
        if complete:
            for ident in ('01.01', '01.02', '02.01', 'G42.1', 'G43.1', 'G44.1', '04.01'):
                done_task(self.root, ident, message='Verified ' + ident)
        return Tracker(self.root)

    def transfer(self, **kwargs):
        return request(dict(milestones={'red': {'items': ['01.01']}, 'blue': {'items': ['01.02', '02.01']}},
            gates={'G44.1': {'requires': ['G42.1', 'G43.1']}},
            obligations=[decision('G42.1', '01.02', 'blue')]), **kwargs)

    def approve(self, raw):
        raw = deepcopy(raw)
        _, preview = reorganize_milestones(self.root, raw, dry_run=True)
        raw['actions'] = preview['required_actions']
        return raw

    def apply(self, raw):
        return reorganize_milestones(self.root, self.approve(raw))

    def test_final_graph_swaps_owners_without_intermediate_duplicate_or_unowned_work(self):
        initialize(self.root)
        for ident in ('01.01','02.01','G42.1','G43.1'): add_task(self.root,ident,title=ident)
        change_milestone(self.root,'add','red',title='Red',items=['01.01'],gate='G42.1',convert_gate=True)
        change_milestone(self.root,'add','blue',title='Blue',items=['02.01'],gate='G43.1',convert_gate=True,ownership='required')
        raw=request(dict(milestones={'red':{'items':['02.01']},'blue':{'items':['01.01']}},
                         obligations=[decision('G42.1','01.01','blue'),decision('G43.1','02.01','red')]))
        after,_=self.apply(raw)
        self.assertEqual(after.milestone_membership,{'02.01':['red'],'01.01':['blue']})
        check_project(after,generated=True)

    def test_transfer_preserves_identity_definitions_order_and_retained_holds(self):
        self.world()
        change_sequence(self.root, 'add', 'work', title='Actual order', items=['01.01','01.02'])
        change_state(self.root, 'defer', ident='01.02', reason='Wait retained', indefinite=True)
        before = Tracker(self.root); saved = managed(self.root); raw = self.transfer(request_id='owners:1')
        with forbid_providers():
            _, preview = reorganize_milestones(self.root, raw, dry_run=True)
            self.assertEqual(saved, managed(self.root))
            self.assertFalse(preview['can_apply'])
            self.assertTrue(preview['delivery']['decisions_valid'])
            # Version-2 records keep changed entries only; the unchanged order and hold are counted.
            self.assertNotIn('work', preview['delivery']['sequence_order'])
            self.assertEqual(preview['delivery']['holds'], {})
            self.assertEqual(preview['delivery']['unchanged']['sequences'], len(before.sequences))
            self.assertEqual(preview['delivery']['unchanged']['holds'], 1)
            raw = self.approve(raw)
            after, applied = reorganize_milestones(self.root, raw)
        self.assertTrue(applied['changed'])
        self.assertEqual(after.milestone_membership['01.02'], ['blue'])
        self.assertEqual(before.state['deferrals'], after.state['deferrals'])
        self.assertEqual(before.config.done.read_bytes(), after.config.done.read_bytes())
        self.assertEqual(list(before.tasks), list(after.tasks))
        for ident, task in before.tasks.items():
            self.assertEqual(task.description, after.tasks[ident].description)
            self.assertEqual(task.title, after.tasks[ident].title)
            if ident != 'G44.1': self.assertEqual(task.metadata, after.tasks[ident].metadata)
        current = managed(self.root)
        _, retry = reorganize_milestones(self.root, raw)
        self.assertTrue(retry['already_applied']); self.assertEqual(current, managed(self.root))
        check_project(after, generated=True, strict_evidence=True)

    def test_missing_obligation_and_missing_release_coverage_cannot_publish(self):
        self.world(); raw = self.transfer()
        raw['delivery']['obligations'] = []
        before = managed(self.root)
        _, preview = reorganize_milestones(self.root, raw, dry_run=True)
        self.assertEqual(preview['delivery']['missing_obligations'], [{'gate':'G42.1','prerequisite':'01.02'}])
        with self.assertRaises(TaskError): reorganize_milestones(self.root, self.approve(raw))
        raw = self.transfer(); raw['delivery']['gates'] = {}
        _, preview = reorganize_milestones(self.root, raw, dry_run=True)
        self.assertFalse(preview['delivery']['decisions_valid'])
        self.assertIn('G44.1', str(preview['delivery']['invalid_obligations']))
        with self.assertRaises(TaskError): reorganize_milestones(self.root, self.approve(raw))
        self.assertEqual(before, managed(self.root))

    def test_completed_classification_reopens_only_affected_claims_and_keeps_snapshots(self):
        before = self.world(complete=True); journal = before.config.done.read_bytes()
        snapshots = [r.acceptance for r in read_journal(before.config.done).records]
        raw = self.approve(self.transfer())
        self.assertEqual(raw['actions']['reopen'], ['04.01','G42.1','G43.1','G44.1'])
        after, report = reorganize_milestones(self.root, raw)
        self.assertTrue({'01.01','01.02','02.01'} <= after.done)
        self.assertFalse({'G42.1','G43.1','G44.1','04.01'} & after.done)
        self.assertEqual(after.state['completions'], before.state['completions'])
        self.assertEqual(journal, after.config.done.read_bytes())
        self.assertEqual(snapshots, [r.acceptance for r in read_journal(after.config.done).records])
        composition = report['event']['composition']
        self.assertEqual((composition['version'], composition['delivery']['version']), (3, 2))
        from queuetie.sequence_transfer_composition import involved
        # Cycle context covers what the operation can change, not every obligation endpoint.
        self.assertEqual(set(composition['cycle_context']), set(involved(report['event']['request'], delivery=False)))
        self.assertTrue({'04.01','G42.1','G43.1','G44.1'} <= set(composition['cycle_context']))
        self.assertFalse(after.milestone_status('red')['acceptance']['accepted'])
        check_project(after, generated=True, strict_evidence=True)

    def test_whole_unit_moves_with_completed_partner(self):
        self.world()
        edit_task(self.root, '01.01', also=['01.02'], changes={'unit':'pair'})
        done_task(self.root, '01.01', message='Historical partner')
        before = managed(self.root)
        with self.assertRaisesRegex(TaskError, 'split joint unit'): self.apply(self.transfer())
        self.assertEqual(before, managed(self.root))
        raw = self.transfer()
        raw['delivery']['milestones'] = {'red':{'items':[]}, 'blue':{'items':['01.01','01.02','02.01']}}
        raw['delivery']['obligations'].append(decision('G42.1','01.01','blue'))
        after, _ = self.apply(raw)
        self.assertEqual(after.milestone_membership['01.01'], ['blue'])
        self.assertIn('01.01', after.done)

    def test_legacy_conversion_together_preserves_final_edge_explicitly(self):
        initialize(self.root)
        for ident in ('12.01','12.02','G12.1','G12.2','G13.1'):
            add_task(self.root, ident, title=ident, requires=['G12.2'] if ident=='G13.1' else [])
        raw = request(dict(milestones={
            'first':{'title':'First','items':['12.01'],'gate':'G12.1'},
            'second':{'title':'Second','items':['12.02'],'gate':'G12.2'}},
            convert_gates=['G12.1','G12.2'], gates={'G12.2':{'requires':['G12.1']}},
            obligations=[decision('G12.1','12.02','second'), decision('G12.2','12.01','first')]))
        # Preserving both releases does not require introducing a cyclic first -> second edge.
        after, report = self.apply(raw)
        self.assertEqual(after.edges['G12.2']['G12.1'], ['requires'])
        self.assertIn({'gate':'G12.2','prerequisite':'G12.1'}, report['delivery']['explicit_replacements'])
        self.assertEqual(after.milestone_membership['12.01'], ['first'])
        check_project(after, generated=True)

    def test_typed_legacy_final_replacement_uses_retained_boundary_binding(self):
        from queuetie.milestone_reorganization import validate_record
        references = ['task:G12.1:completion', 'milestone:first:acceptance', 'sequence:checks:acceptance']
        for reference in references:
            with self.subTest(reference=reference), tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                initialize(root)
                for ident in ('12.01', '12.02', 'G12.1', 'G12.2'):
                    add_task(root, ident, title=ident)
                change_sequence(root, 'add', 'checks', title='Checks', items=['12.01', 'G12.1'])
                raw = request(dict(milestones={
                    'first': dict(title='First', items=['12.01'], gate='G12.1'),
                    'second': dict(title='Second', items=['12.02'], gate='G12.2')},
                    convert_gates=['G12.1', 'G12.2'], gates={'G12.2': dict(requires=[reference])},
                    obligations=[decision('G12.1', '12.02', 'second'), decision('G12.2', '12.01', 'first')]),
                    request_id='typed:legacy-final')
                _, preview = reorganize_milestones(root, raw, dry_run=True)
                raw['actions'] = preview['required_actions']
                tracker, applied = reorganize_milestones(root, raw)
                self.assertIn('typed requires ' + reference, tracker.edges['G12.2']['G12.1'])
                saved = managed(root)
                self.assertTrue(reorganize_milestones(root, raw)[1]['already_applied'])
                self.assertEqual(saved, managed(root))
                retained = deepcopy(applied['event']['composition']['delivery'])
                intent = deepcopy(applied['event']['request']['delivery'])
                retained['gate_prerequisites']['G12.2']['after']['requires'] = ['milestone:second:acceptance']
                intent['gates']['G12.2']['requires'] = ['milestone:second:acceptance']
                with self.assertRaisesRegex(TaskError, 'invalid retained explicit replacement'):
                    validate_record(retained, intent, set(tracker.tasks))
                check_project(tracker, generated=True, strict_evidence=True)

    def test_new_historical_association_is_ready_but_not_accepted_and_noop_is_readonly(self):
        self.world(complete=True)
        add_task(self.root, 'G45.1', title='New historical review')
        raw = request(dict(milestones={'historical':{'title':'History','gate':'G45.1','items':['01.01']}},
                           convert_gates=['G45.1']))
        before = Tracker(self.root); journal = before.config.done.read_bytes()
        after, _ = self.apply(raw)
        self.assertTrue(after.milestone_status('historical')['implementation_complete'])
        self.assertFalse(after.milestone_status('historical')['acceptance']['accepted'])
        self.assertIn('01.01',after.done); self.assertEqual(journal,after.config.done.read_bytes())
        unchanged = request(dict(milestones={'historical':{'items':['01.01']}}))
        saved = managed(self.root)
        _, report = reorganize_milestones(self.root, unchanged)
        self.assertFalse(report['changed']); self.assertEqual(saved,managed(self.root))

    def test_stale_review_extra_consent_and_invalid_graph_publish_nothing(self):
        self.world(); raw = self.approve(self.transfer())
        _, preview = reorganize_milestones(self.root, raw, dry_run=True)
        edit_task(self.root,'01.02',changes={'description':'New reviewed definition'})
        before = managed(self.root)
        with self.assertRaises(TaskError): reorganize_milestones(self.root, raw, expected_revision=preview['revision'])
        raw['actions']['reopen']=['01.01']
        with self.assertRaises(TaskError): reorganize_milestones(self.root, raw)
        raw=self.transfer(); raw['delivery']['gates']['G42.1']={'requires':['G44.1']}
        with self.assertRaises(TaskError): self.apply(raw)
        self.assertEqual(before,managed(self.root))

    def test_withdrawal_uses_native_planning_and_exact_hold_cleanup(self):
        self.world()
        change_sequence(self.root,'add','order',title='Order',items=['01.01','01.02'])
        change_state(self.root,'defer',ident='01.02',reason='Waiting',indefinite=True)
        raw=request(dict(milestones={'red':{'items':['01.01']}}, obligations=[
            dict(gate=g,prerequisite='01.02',withdrawal={'reason':'Scope withdrawn','commitment':True})
            for g in ('G42.1','G44.1')]),
            planning={'targets':['01.02'],'disposition':'unplanned','reason':'Withdraw unsupported commitment'})
        raw.update(targets=['01.02'],source={'01.02':{'sequence':'order','position':1}})
        raw=self.approve(raw)
        self.assertEqual(raw['actions']['cancel_deferrals'],['01.02'])
        before=Tracker(self.root)
        after, report=reorganize_milestones(self.root,raw)
        self.assertEqual(after.tasks['01.02'].disposition,'unplanned')
        self.assertNotIn('01.02',after.state['deferrals'])
        self.assertEqual(after.sequences['order'].items,('01.01',))
        self.assertEqual(after.tasks['01.02'].description,before.tasks['01.02'].description)
        child=report['event']['composition']['planning_event']
        self.assertEqual(child['reason'],'Withdraw unsupported commitment')
        check_project(after,generated=True)

    def test_active_gate_change_requires_exact_selection_clear(self):
        self.world()
        for ident in ('01.01','01.02'): done_task(self.root,ident,message='Implementation verified')
        change_state(self.root,'select',ident='G42.1',reason='Review this ready acceptance gate')
        raw=request(dict(gates={'G42.1':{'requires':['G43.1']}}))
        raw=self.approve(raw)
        self.assertEqual(raw['actions']['clear_selection'],['G42.1'])
        after,_=reorganize_milestones(self.root,raw)
        self.assertIsNone(after.state['current'])
        self.assertEqual(after.state['selections'][-1]['task'],'G42.1')

    def test_gate_association_swap_reconciles_obligations_in_the_final_graph(self):
        self.world()
        raw=request(dict(milestones={'red':{'gate':'G43.1'},'blue':{'gate':'G42.1'}},
            gates={'G44.1':{'requires':['G42.1','G43.1']}}, obligations=[
                decision('G42.1','01.01','red'),decision('G42.1','01.02','red'),decision('G43.1','02.01','blue')]))
        after,_=self.apply(raw)
        self.assertEqual(after.milestone_gates,{'G43.1':'red','G42.1':'blue'})
        self.assertEqual(after.milestone_membership['01.01'],['red'])
        check_project(after,generated=True)

    def test_deliberate_sequence_move_is_composed_with_ownership_transfer(self):
        self.world()
        change_sequence(self.root,'add','first-order',title='First',items=['01.01','01.02'])
        change_sequence(self.root,'add','second-order',title='Second',items=['02.01'])
        raw=self.transfer()
        raw.update(targets=['01.02'],source={'01.02':{'sequence':'first-order','position':1}},
                   destination='second-order',position=1)
        after,report=self.apply(raw)
        self.assertEqual(after.sequences['first-order'].items,('01.01',))
        self.assertEqual(after.sequences['second-order'].items,('02.01','01.02'))
        self.assertEqual(report['delivery']['sequence_order']['second-order']['after'],['02.01','01.02'])
        self.assertEqual(len(after.state['sequence_transfers']),1)

    def test_completed_legacy_conversion_reopens_gate_without_inventing_old_snapshot(self):
        initialize(self.root)
        for ident in ('12.01','G12.1'):
            add_task(self.root,ident,title=ident)
            done_task(self.root,ident,message='Original legacy claim')
        journal=(self.root/'DONE.md').read_bytes()
        raw=request(dict(milestones={'new':{'title':'New','items':['12.01'],'gate':'G12.1'}},convert_gates=['G12.1']))
        raw=self.approve(raw)
        self.assertEqual(raw['actions']['reopen'],['G12.1'])
        after,_=reorganize_milestones(self.root,raw)
        self.assertIn('12.01',after.done);self.assertNotIn('G12.1',after.done)
        self.assertEqual(journal,(self.root/'DONE.md').read_bytes())
        self.assertIsNone(read_journal(self.root/'DONE.md').by_task['G12.1'][0].acceptance)

    def test_remaining_legacy_final_gate_change_is_explicitly_acknowledged(self):
        initialize(self.root)
        for ident in ('12.01','G12.1','G12.2','G12.3','G13.1'): add_task(self.root,ident,title=ident)
        raw=request(dict(milestones={'last':{'title':'Last','items':['12.01'],'gate':'G12.3'}},
            convert_gates=['G12.3'],gates={'G12.3':{'requires':['G12.1','G12.2']}}))
        raw=self.approve(raw)
        self.assertEqual(raw['actions']['acknowledge_gates'],['G12.2','G12.3'])
        after,_=reorganize_milestones(self.root,raw)
        self.assertEqual(after.edges['G12.2']['G12.1'],['final group gate'])
        self.assertEqual(after.edges['G13.1'],{})

    def test_scope_withdrawal_is_explicit_and_does_not_unplan_implementation(self):
        self.world(); raw=self.transfer()
        raw['delivery']['gates']={}
        raw['delivery']['obligations'].append(dict(gate='G44.1',prerequisite='01.02',
            withdrawal={'reason':'Exclude this owned commitment from this release scope','commitment':False}))
        after,report=self.apply(raw)
        self.assertEqual(after.tasks['01.02'].disposition,'planned')
        self.assertEqual(after.milestone_membership['01.02'],['blue'])
        self.assertEqual(after.state['planning_events'],[])
        self.assertFalse(report['event']['completion_evidence'])

    def test_raw_task_dependency_cannot_hide_lost_consumer_acceptance(self):
        self.world(); raw = self.transfer()
        raw['delivery']['gates'] = {'G42.1': {'requires': ['01.02']}}
        raw['delivery']['obligations'] = [dict(gate='G42.1', prerequisite='01.02',
            withdrawal={'reason':'Move acceptance to its new owner', 'commitment':False})]
        before = managed(self.root)
        _, preview = reorganize_milestones(self.root, raw, dry_run=True)
        self.assertEqual(preview['delivery']['missing_obligations'],
                         [{'gate':'G44.1', 'prerequisite':'01.02'}])
        with self.assertRaises(TaskError): reorganize_milestones(self.root, self.approve(raw))
        self.assertEqual(before, managed(self.root))
        raw['delivery']['obligations'].append(dict(gate='G44.1', prerequisite='01.02',
            withdrawal={'reason':'Release explicitly excludes the new acceptance scope', 'commitment':False}))
        after, _ = self.apply(raw)
        self.assertEqual(after.tasks['01.02'].disposition, 'planned')
        self.assertEqual(after.milestone_membership['01.02'], ['blue'])
        self.assertIn('01.02', after.edges['G42.1'])

    def test_conversion_accounts_for_scope_loss_with_retained_raw_dependency(self):
        initialize(self.root)
        for ident in ('12.01', '12.02', 'G12.1', 'G13.1', 'G14.1'):
            add_task(self.root, ident, title=ident, requires=['G12.1'] if ident == 'G13.1' else [])
        raw = request(dict(milestones={
            'first': {'title':'First', 'items':['12.01'], 'gate':'G12.1'},
            'second': {'title':'Second', 'items':['12.02'], 'gate':'G14.1'}},
            convert_gates=['G12.1', 'G14.1'], gates={
                'G12.1': {'requires':['12.02']}, 'G13.1': {'requires':['G12.1', 'G14.1']}}))
        before = managed(self.root)
        _, preview = reorganize_milestones(self.root, raw, dry_run=True)
        self.assertEqual(preview['delivery']['missing_obligations'],
                         [{'gate':'G12.1', 'prerequisite':'12.02'}])
        with self.assertRaises(TaskError): reorganize_milestones(self.root, self.approve(raw))
        self.assertEqual(before, managed(self.root))
        raw['delivery']['obligations'] = [decision('G12.1', '12.02', 'second')]
        after, _ = self.apply(raw)
        self.assertEqual(after.edges['G12.1']['12.02'], ['requires'])
        self.assertEqual(after.milestone_membership['12.02'], ['second'])

    def test_malformed_or_unrelated_lifecycle_intent_never_publishes(self):
        self.world(); before=managed(self.root)
        cases=[]
        raw=self.transfer();raw['delivery']['gates']['01.01']={'requires':[]};cases.append(raw)
        raw=self.transfer();raw['delivery']['obligations']*=2;cases.append(raw)
        raw=self.transfer();raw['delivery']['complete']=['G42.1'];cases.append(raw)
        raw=self.transfer();raw['planning']={'targets':['01.02'],'disposition':'planned','reason':'Not withdrawal'};cases.append(raw)
        raw=self.transfer();raw['delivery']['obligations'][0]={'gate':'G42.1','prerequisite':'01.02',
            'withdrawal':{'reason':'Claimed withdrawal without a planning action','commitment':True}};cases.append(raw)
        for raw in cases:
            with self.subTest(raw=raw):
                with self.assertRaises(TaskError): reorganize_milestones(self.root,raw)
                self.assertEqual(before,managed(self.root))
