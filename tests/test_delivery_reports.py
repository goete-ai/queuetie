"""Declared release coverage and truthful current delivery dimensions."""
from copy import deepcopy
import json

from disposition_storage_support import managed, forbid_providers
from queuetie.comparison import compare_catalogues
from queuetie.errors import TaskError
from queuetie.journal import read_journal
from queuetie.milestone_ops import change_milestone
from queuetie.operations import add_task, change_state, done_task, edit_task, initialize
from queuetie.release_ops import change_release
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker
from queuetie.validation import check_project
from test_product import ProductCase


class DeliveryReportTests(ProductCase):
    def world(self, *, complete=False):
        initialize(self.root)
        for ident in ('09.01','01.01','01.02','02.01','G42.1','G43.1','G44.1','G45.1'):
            add_task(self.root,ident,title='Preserved '+ident,requires=['09.01'] if ident=='01.02' else [],
                     labels=['visible'] if ident=='01.01' else ['other'])
        change_milestone(self.root,'add','alpha',title='Alpha',items=['01.01','01.02'],gate='G42.1',convert_gate=True)
        change_milestone(self.root,'add','beta',title='Beta',items=['02.01'],gate='G43.1',convert_gate=True)
        change_release(self.root,'add','v1',title='Version one',gate='G44.1',convert_gate=True,
                       commitments=[{'milestone':'alpha'},{'milestone':'beta'}],requires=['G42.1'])
        if complete:
            for ident in ('09.01','01.01','01.02','02.01','G42.1','G43.1'):
                done_task(self.root,ident,message='Verified '+ident)
        return Tracker(self.root)

    def accept(self):
        change_release(self.root,'edit','v1',requires=['G42.1','G43.1'])
        done_task(self.root,'G44.1',message='Verified release coverage and acceptance')
        return Tracker(self.root)

    def test_missing_declared_gate_blocks_acceptance_without_adding_edges(self):
        tracker=self.world(complete=True); before=managed(self.root)
        report=tracker.release_status('v1')
        self.assertEqual(report['coverage']['missing_gates'],['G43.1'])
        self.assertNotIn('G43.1',tracker.edges['G44.1'])
        with self.assertRaisesRegex(TaskError,'coverage'): done_task(self.root,'G44.1',message='Cannot accept omitted scope')
        self.assertEqual(before,managed(self.root))
        after=self.accept(); report=after.release_status('v1')
        self.assertTrue(report['acceptance']['accepted'])
        self.assertEqual(report['acceptance']['snapshot']['schema'],2)
        self.assertTrue(report['acceptance']['snapshot']['scope']['release']['coverage']['valid'])
        check_project(after,generated=True,strict_evidence=True)

    def test_implementation_ready_acceptance_and_planning_are_separate(self):
        self.world(complete=True)
        add_task(self.root,'08.01',title='Unplanned idea',disposition='unplanned')
        add_task(self.root,'08.02',title='Rejected idea',disposition='rejected',reason='Not requested')
        report=Tracker(self.root).release_status('v1')
        self.assertTrue(report['implementation_complete'])
        self.assertTrue(report['implementation_finished_acceptance_pending'])
        self.assertTrue(report['gate']['prerequisite_ready'])
        self.assertFalse(report['acceptance']['accepted'])
        self.assertEqual(report['counts']['implementation']['total'],3)
        self.assertEqual(report['counts']['gates']['total'],2)
        self.assertEqual(report['inventory_counts'],{'unplanned':1,'rejected':1})

    def test_filters_and_pages_keep_full_coverage_and_external_blocker_paths(self):
        tracker=self.world()
        report=tracker.release_status('v1',labels=['visible'],limit=1,blocker_detail='frontier')  # 39.01: rows with paths
        self.assertEqual([r['task'] for r in report['members']],['01.01'])
        self.assertEqual(report['counts']['implementation']['runnable'],2)
        self.assertEqual(report['counts']['implementation']['blocked'],1)
        self.assertEqual(report['coverage']['missing_gates'],['G43.1'])
        external=next(r for r in report['blockers'] if r['member']=='01.02' and r['task']=='09.01')
        self.assertTrue(external['outside_filter']);self.assertTrue(external['outside_scope'])
        self.assertEqual(external['path'][0]['kinds'],['requires'])
        second=tracker.release_status('v1',sort='id',limit=1,offset=1)
        self.assertEqual([r['task'] for r in second['members']],['01.02'])
        self.assertEqual(second['pagination']['next_offset'],2)
        empty=tracker.release_status('v1',offset=99)
        self.assertEqual(empty['members'],[]);self.assertFalse(empty['implementation_complete'])
        self.assertEqual(report['coverage'],empty['coverage'])

    def test_joint_units_and_overlapping_commitments_are_counted_once(self):
        self.world()
        for ident in ('03.01','03.02'):add_task(self.root,ident,title=ident,unit='pair')
        change_milestone(self.root,'edit','beta',items=['02.01','03.01','03.02'])
        change_release(self.root,'edit','v1',commitments=[{'milestone':'alpha'},{'milestone':'beta'},
                       {'task':'01.01'},{'task':'03.01'},{'task':'03.02'}],requires=['G42.1','G43.1'])
        report=Tracker(self.root).release_status('v1')
        self.assertTrue(report['coverage']['valid'])
        self.assertEqual(report['counts']['implementation']['total'],5)
        self.assertEqual(report['counts']['units']['total'],4)
        self.assertEqual(Tracker(self.root).milestone_membership['01.01'],['alpha'])
        change_release(self.root,'edit','v1',commitments=[{'task':'03.01'}])
        self.assertIn('split-unit',[p['code'] for p in Tracker(self.root).release_status('v1')['coverage']['problems']])

    def test_raw_completion_is_not_owner_acceptance_and_unowned_is_diagnosed(self):
        self.world()
        change_release(self.root,'edit','v1',commitments=[{'task':'02.01'},{'task':'09.01'}],requires=['G42.1','02.01'])
        report=Tracker(self.root).release_status('v1')
        self.assertIn('G43.1',report['coverage']['missing_gates'])
        self.assertIn('unowned-commitment',[p['code'] for p in report['coverage']['problems']])

    def test_off_plan_reference_is_diagnosed_outside_committed_implementation_counts(self):
        self.world()
        add_task(self.root,'08.01',title='Idea',disposition='unplanned')
        change_release(self.root,'edit','v1',commitments=[{'task':'08.01'}])
        report=Tracker(self.root).release_status('v1')
        self.assertEqual(report['counts']['implementation']['total'],0)
        self.assertEqual(report['inventory_counts']['unplanned'],1)
        self.assertIn('off-plan-or-archived-commitment',[p['code'] for p in report['coverage']['problems']])
        self.assertFalse(report['gate']['acceptance_ready'])
        self.assertFalse(report['implementation_finished_acceptance_pending'])

    def test_unknown_historical_gate_acceptance_cannot_accept_a_new_release(self):
        from queuetie.lifecycle import reopen_task
        initialize(self.root)
        for ident in ('01.01','G42.1','G44.1'):add_task(self.root,ident,title=ident)
        for ident in ('01.01','G42.1'):done_task(self.root,ident,message='Retained legacy verification')
        # A retained imported scoped definition has no invented acceptance snapshot.
        tracker=Tracker(self.root)
        atomic_write(tracker.config.tasks,tracker.catalogue_text+
            '\n## Milestone old — Imported scope\n\n<!-- milestone: {"items": ["01.01"], "gate": "G42.1"} -->\n\n')
        change_release(self.root,'add','v1',title='New release',gate='G44.1',convert_gate=True,
                       commitments=[{'milestone':'old'}],requires=['G42.1'])
        before=managed(self.root)
        self.assertEqual(Tracker(self.root).milestone_status('old')['acceptance']['state'],'unknown')
        with self.assertRaisesRegex(TaskError,'acceptance.*unknown'):
            done_task(self.root,'G44.1',message='Cannot substitute historical completion')
        self.assertEqual(before,managed(self.root))
        reopen_task(self.root,'G42.1',reason='Record scoped acceptance under the imported contract')
        done_task(self.root,'G42.1',message='Scoped acceptance verified')
        done_task(self.root,'G44.1',message='Release verified with actual prerequisite acceptance')
        self.assertTrue(Tracker(self.root).release_status('v1')['acceptance']['accepted'])

    def test_historical_multiple_owners_need_explicit_acceptance_context(self):
        self.world(complete=True)
        change_milestone(self.root,'add','historical',title='Historical',items=['01.01'],gate='G45.1',convert_gate=True)
        change_release(self.root,'edit','v1',commitments=[{'task':'01.01'}])
        self.assertIn('ambiguous-owner',[p['code'] for p in Tracker(self.root).release_status('v1')['coverage']['problems']])
        change_release(self.root,'edit','v1',commitments=[{'task':'01.01','milestone':'alpha'}])
        self.assertTrue(Tracker(self.root).release_status('v1')['coverage']['valid'])

    def test_release_names_create_no_order_and_prior_gate_is_explicit(self):
        self.world(complete=True)
        change_release(self.root,'add','v0',title='Version zero',gate='G45.1',convert_gate=True,commitments=[])
        tracker=Tracker(self.root)
        self.assertEqual(tracker.edges['G45.1'],{})
        self.assertTrue(tracker.release_status('v0')['gate']['prerequisite_ready'])
        self.assertFalse(tracker.release_status('v0')['acceptance']['accepted'])
        change_release(self.root,'edit','v1',requires=['G42.1','G43.1','G45.1'])
        with self.assertRaises(TaskError):done_task(self.root,'G44.1',message='Previous acceptance pending')
        done_task(self.root,'G45.1',message='Explicit empty release acceptance')
        done_task(self.root,'G44.1',message='Explicit release acceptance')
        frozen=Tracker(self.root).release_status('v1')['acceptance']['snapshot']
        self.assertIsNotNone(frozen['evidence']['G45.1']['acceptance_digest'])

    def test_future_work_does_not_expand_release_and_title_does_not_change_scope(self):
        self.world(complete=True);tracker=self.accept()
        frozen=tracker.release_status('v1')['acceptance']['snapshot']
        add_task(self.root,'05.01',title='Future commitment')
        add_task(self.root,'G46.1',title='Future acceptance')
        change_milestone(self.root,'add','future',title='Future',items=['05.01'],gate='G46.1',convert_gate=True)
        change_release(self.root,'edit','v1',title='Renamed release')
        after=Tracker(self.root).release_status('v1')
        self.assertTrue(after['acceptance']['accepted']);self.assertNotIn('05.01',after['items'])
        self.assertEqual(frozen,after['acceptance']['snapshot'])
        with self.assertRaises(TaskError):change_release(self.root,'edit','v1',commitments=[{'milestone':'future'}])

    def test_scope_comparison_ignores_order_but_explains_semantic_change(self):
        tracker=self.world();path=self.root/'incoming.md'
        text=tracker.catalogue_text
        before='"commitments": [{"milestone": "alpha"}, {"milestone": "beta"}]'
        self.assertIn(before,text)
        path.write_text(text.replace(before,'"commitments": [{"milestone": "beta"}, {"milestone": "alpha"}]'),encoding='utf-8')
        self.assertFalse(any(compare_catalogues(tracker,path).values()))
        path.write_text(text.replace(before,'"commitments": [{"milestone": "alpha"}]'),encoding='utf-8')
        report=compare_catalogues(tracker,path)
        self.assertEqual(report['release_changes'][0]['release'],'v1')
        self.assertIn('G44.1',[r['gate'] for r in report['acceptance_scope_changes']])

    def test_explicit_prerequisite_permutation_has_no_semantic_scope_change(self):
        self.world()
        change_release(self.root,'edit','v1',requires=['G42.1','G43.1'])
        tracker=Tracker(self.root);task=tracker.tasks['G44.1']
        from queuetie.catalogue import serialize_metadata
        data=deepcopy(task.metadata);data['requires'].reverse()
        incoming=self.root/'permuted.md'
        incoming.write_text(tracker.catalogue_text[:task.metadata_start]+serialize_metadata(data)+
                            tracker.catalogue_text[task.metadata_end:],encoding='utf-8')
        self.assertFalse(any(compare_catalogues(tracker,incoming).values()))

    def test_reports_are_detached_provider_free_and_read_only(self):
        self.world();tracker=Tracker(self.root);before=managed(self.root)
        with forbid_providers():
            report=tracker.delivery_status(limit=1)
            report['releases'][0]['coverage']['commitments'][0]['commitment']['milestone']='forged'
            self.assertEqual(tracker.release_status('v1')['coverage']['commitments'][0]['commitment']['milestone'],'alpha')
        self.assertEqual(before,managed(self.root))

    def test_stale_and_invalid_release_authoring_publish_nothing(self):
        self.world();_,preview=change_release(self.root,'edit','v1',title='New',dry_run=True)
        edit_task(self.root,'09.01',changes={'title':'Changed since preview'})
        before=managed(self.root)
        with self.assertRaises(TaskError):change_release(self.root,'edit','v1',title='New',expected_revision=preview['revision'])
        for row in ([{'task':'G42.1'}],[{'milestone':'missing'}],[{'task':'01.01'},{'task':'01.01'}]):
            with self.assertRaises(TaskError):change_release(self.root,'edit','v1',commitments=row)
        self.assertEqual(before,managed(self.root))

    def test_archived_implementation_remains_in_historical_release_evidence(self):
        from queuetie.lifecycle import reopen_task
        from queuetie.milestone_reorganization import reorganize_milestones
        from queuetie.removal import remove_tasks
        self.world(complete=True);tracker=self.accept()
        frozen=tracker.release_status('v1')['acceptance']['snapshot']
        reopen_task(self.root,'G43.1',reason='Withdraw beta from this release',also=['G44.1'])
        change_release(self.root,'edit','v1',commitments=[{'milestone':'alpha'}])
        request=dict(targets=[],source={},destination=None,position=None,reason='Withdraw beta implementation',
            planning={'targets':['02.01'],'disposition':'unplanned','reason':'Withdraw beta implementation'},
            delivery={'milestones':{'beta':{'items':[]}},'obligations':[
                {'gate':g,'prerequisite':'02.01','withdrawal':{'reason':'Withdraw this commitment','commitment':True}}
                for g in ('G43.1','G44.1')]})
        _,preview=reorganize_milestones(self.root,request,dry_run=True)
        request['actions']=preview['required_actions']
        reorganize_milestones(self.root,request)
        remove_tasks(self.root,['02.01'])
        tracker=Tracker(self.root);report=tracker.release_status('v1')
        self.assertIn('02.01',tracker.state['removed'])
        self.assertFalse(report['acceptance']['accepted'])
        self.assertEqual(report['acceptance_history'][0]['snapshot'],frozen)
        self.assertIn('02.01',report['acceptance_history'][0]['snapshot']['evidence'])
        check_project(tracker,generated=True,strict_evidence=True)

    def test_frozen_release_coverage_is_recomputed_from_captured_contracts(self):
        from queuetie.acceptance import fingerprint,validate_snapshot
        self.world(complete=True);tracker=self.accept()
        frozen=tracker.release_status('v1')['acceptance']['snapshot']
        changed=deepcopy(frozen)
        changed['scope']['contracts']['G44.1']['release']['coverage']['required_gates']=[]
        changed['scope']['release']=deepcopy(changed['scope']['contracts']['G44.1']['release'])
        changed['scope_revision']=fingerprint(changed['scope'])
        changed['revision']=fingerprint({k:changed[k] for k in ('scope_revision','evidence','gate_history')})
        with self.assertRaises(TaskError):validate_snapshot(changed)
