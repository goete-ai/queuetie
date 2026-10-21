"""Milestone membership, shared graph, ownership and publication boundaries."""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import shutil
import tempfile
from unittest import mock

from queuetie.comparison import compare_catalogues
from queuetie.config import Config
from queuetie.errors import TaskError
from queuetie.lifecycle import reopen_task
from queuetie.milestone_ops import change_milestone
from queuetie.milestones import read_milestones
from queuetie.operations import add_task, change_state, done_task, edit_task, initialize
from queuetie.removal import remove_tasks
from queuetie.sequence_ops import change_sequence
from queuetie.state_storage import decode_state, dumps_state
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker
from queuetie.validation import check_project
from disposition_storage_support import as_schema, forbid_providers, managed, PATHS
from test_product import ProductCase, ROOT


class MilestoneTests(ProductCase):
    def foundation(self, paths=None):
        initialize(self.root, paths=paths)
        add_task(self.root, '01.01', title='First café', description='Preserve prose.', aliases=['first'])
        add_task(self.root, '02.01', title='Independent')
        add_task(self.root, 'G42.1', title='Accept feature')

    def milestone(self, **kwargs):
        return change_milestone(self.root, 'add', 'feature', title='Feature', gate='G42.1',
                                convert_gate=True, items=['01.01', '02.01'], **kwargs)

    def test_unordered_cross_group_roundtrip_preserves_tasks_history_and_provider_boundary(self):
        self.foundation()
        catalogue=self.root/'TASKS.md'
        atomic_write(catalogue,catalogue.read_text()+'\n\n\n')
        prior = Tracker(self.root)
        with forbid_providers():
            tracker, result = self.milestone()
            self.assertTrue(result['changed'])
            self.assertEqual(tracker.edges['G42.1'], {'01.01':['milestone feature'], '02.01':['milestone feature']})
            result['gate_effects']['G42.1']['after'][0]['kinds'].append('caller mutation')
            self.assertNotIn('caller mutation',tracker.edges['G42.1']['01.01'])
            self.assertEqual([r['tasks'] for r in tracker.ready_units()], [['01.01'], ['02.01']])
            self.assertEqual([t.body for t in tracker.tasks.values()], [t.body for t in prior.tasks.values()])
            self.assertTrue(tracker.file_bytes('tasks').startswith(prior.file_bytes('tasks')))
            self.assertEqual(tracker.file_bytes('done'), prior.file_bytes('done'))
            # State changes only by the scope history recording the new membership (38.02).
            unrecorded = lambda state: {k: v for k, v in state.items() if k != 'scope_history'}
            self.assertEqual(unrecorded(tracker.state), unrecorded(prior.state))
            self.assertGreater(len(tracker.state['scope_history']['events']), len(prior.state['scope_history']['events']))
            before = managed(self.root)
            change_milestone(self.root, 'edit', 'feature', items=['02.01','first'])
            self.assertEqual(managed(self.root), before)
            detail = Tracker(self.root).status('01.01')['delivery_membership']
            self.assertEqual((detail['primary_owner'],detail['milestones'],detail['group_gates']), ('feature',['feature'],[]))

    def test_previews_reserve_nothing_and_revision_binds_current_inputs(self):
        self.foundation()
        (self.root/'.task-state.lock').unlink(missing_ok=True)
        before = managed(self.root)
        _, proposal = self.milestone(dry_run=True)
        self.assertFalse((self.root/'.task-state.lock').exists())
        self.assertEqual(before, managed(self.root))
        self.assertTrue(proposal['can_apply'])
        self.assertFalse(proposal['event_identity_reserved'])
        self.assertEqual(len(proposal['dependencies']['added']),2)
        edit_task(self.root,'01.01',changes={'labels':['changed']})
        with self.assertRaisesRegex(TaskError,'preview again'):
            self.milestone(expected_revision=proposal['revision'])
        _, fresh = self.milestone(dry_run=True)
        self.milestone(expected_revision=fresh['revision'])

    def test_whole_unit_includes_completed_partners_and_ordinary_add_validates_it(self):
        self.foundation()
        edit_task(self.root,'01.01',changes={'unit':'codec'})
        done_task(self.root,'01.01',message='Historical partner verified.')
        add_task(self.root,'01.02',title='Partner',unit='codec')
        with self.assertRaisesRegex(TaskError,'split joint unit'): self.milestone()
        change_milestone(self.root,'add','feature',title='Feature',gate='G42.1',convert_gate=True,
                         items=['01.01','01.02','02.01'])
        before=managed(self.root)
        with self.assertRaisesRegex(TaskError,'split joint unit'):
            add_task(self.root,'01.03',title='Unplaced partner',unit='codec')
        self.assertEqual(before,managed(self.root))
        add_task(self.root,'01.03',title='Placed partner',unit='codec',in_milestone='feature')
        self.assertEqual(Tracker(self.root).milestone_status('feature')['total'],4)

    def test_duplicate_ownership_and_aliases_are_refused_without_partial_publication(self):
        self.foundation(); self.milestone()
        add_task(self.root,'G43.1',title='Other acceptance')
        before=managed(self.root)
        with self.assertRaisesRegex(TaskError,'duplicate pending'):
            change_milestone(self.root,'add','other',title='Other',items=['01.01'],gate='G43.1',convert_gate=True)
        with self.assertRaisesRegex(TaskError,'duplicate milestone member'):
            change_milestone(self.root,'edit','feature',items=['01.01','first'])
        with self.assertRaisesRegex(TaskError,'multiple milestones'):
            change_milestone(self.root,'add','other',title='Other',gate='G42.1')
        self.assertEqual(before,managed(self.root))

    def test_historical_members_can_overlap_but_reopening_requires_one_owner(self):
        self.foundation()
        done_task(self.root,'01.01',message='Original evidence.')
        self.milestone(); add_task(self.root,'G43.1',title='Historical review')
        change_milestone(self.root,'add','history',title='History',items=['01.01'],gate='G43.1',convert_gate=True)
        before=managed(self.root)
        with self.assertRaisesRegex(TaskError,'duplicate pending'):
            reopen_task(self.root,'01.01',reason='Renew implementation')
        self.assertEqual(before,managed(self.root))

    def test_conversion_preserves_final_edges_external_requirements_and_legacy_scope(self):
        initialize(self.root)
        for ident in ('12.01','G12.1','G12.2','13.01'): add_task(self.root,ident,title=ident)
        before=managed(self.root)
        with self.assertRaisesRegex(TaskError,'requires --convert-gate'):
            change_milestone(self.root,'add','delivery',title='Delivery',gate='G12.2',items=['12.01'])
        with self.assertRaisesRegex(TaskError,'explicitly replace'):
            change_milestone(self.root,'add','delivery',title='Delivery',gate='G12.2',items=['12.01'],convert_gate=True)
        self.assertEqual(before,managed(self.root))
        tracker,result=change_milestone(self.root,'add','delivery',title='Delivery',gate='G12.2',
            items=['12.01'],convert_gate=True,requires=['G12.1','13.01'])
        self.assertEqual(tracker.edges['G12.2']['G12.1'],['requires'])
        self.assertEqual(tracker.edges['G12.2']['13.01'],['requires'])
        self.assertIn('G12.2',result['gate_effects'])
        add_task(self.root,'12.02',title='Future legacy work')
        tracker=Tracker(self.root)
        self.assertIn('12.02',tracker.edges['G12.1'])
        self.assertNotIn('12.02',tracker.edges['G12.2'])
        self.assertEqual(tracker.status('12.02')['delivery_membership']['group_gates'],['G12.1'])

    def test_conversion_cannot_drop_obligations_or_reinterpret_completed_gate(self):
        self.setup_tasks(); add_task(self.root,'G01.1',title='Accept')
        before=managed(self.root)
        with self.assertRaisesRegex(TaskError,'removes acceptance obligations'):
            change_milestone(self.root,'add','narrow',title='Narrow',gate='G01.1',items=['01.01'],convert_gate=True)
        self.assertEqual(before,managed(self.root))
        for ident in ('01.01','01.02','G01.1'): done_task(self.root,ident,message='Legacy verified.')
        with self.assertRaisesRegex(TaskError,'reopen a completed'):
            change_milestone(self.root,'add','full',title='Full',gate='G01.1',items=['01.01','01.02'],convert_gate=True)

    def test_real_sequence_edges_cycles_and_optional_policy_share_graph_validation(self):
        self.foundation()
        change_sequence(self.root,'add','ordered',title='Order',items=['01.01','02.01'])
        self.milestone()
        self.assertEqual(Tracker(self.root).edges['02.01'],{'01.01':['sequence ordered']})
        before=managed(self.root)
        with self.assertRaisesRegex(TaskError,'cycle'):
            edit_task(self.root,'01.01',changes={'requires':['G42.1']})
        with self.assertRaisesRegex(TaskError,'cycle'):
            change_sequence(self.root,'edit','ordered',items=['G42.1','01.01','02.01'])
        self.assertEqual(before,managed(self.root))
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory); initialize(root,optional_groups=['90'])
            for ident in ('90.01','G42.1'): add_task(root,ident,title=ident)
            with self.assertRaisesRegex(TaskError,'optional'):
                change_milestone(root,'add','invalid',title='Invalid',gate='G42.1',items=['90.01'],convert_gate=True)

    def test_active_gate_cannot_acquire_unfinished_requirements(self):
        self.foundation()
        for ident in ('01.01','02.01'): done_task(self.root,ident,message='Verified.')
        self.milestone(); change_state(self.root,'select',ident='G42.1')
        add_task(self.root,'03.01',title='Independent unfinished')
        before=managed(self.root)
        with self.assertRaisesRegex(TaskError,'block active work'):
            change_milestone(self.root,'edit','feature',items=['01.01','02.01','03.01'])
        with self.assertRaisesRegex(TaskError,'block active work'):
            add_task(self.root,'03.02',title='Direct assignment',in_milestone='feature')
        self.assertEqual(before,managed(self.root))
        change_state(self.root,'select',clear=True)
        change_milestone(self.root,'edit','feature',items=['01.01','02.01','03.01'])

    def test_completed_scope_edits_require_correction_and_retain_prior_evidence(self):
        self.foundation(); self.milestone()
        for ident in ('01.01','02.01','G42.1'): done_task(self.root,ident,message='Acceptance verified.')
        before=managed(self.root)
        for call in (lambda: change_milestone(self.root,'edit','feature',description='Changed acceptance'),
                     lambda: edit_task(self.root,'G42.1',changes={'description':'Changed contract'})):
            with self.assertRaisesRegex(TaskError,'reopen'): call()
            self.assertEqual(before,managed(self.root))
        reopen_task(self.root,'G42.1',reason='Review expanded contract')
        change_milestone(self.root,'edit','feature',description='Changed acceptance')
        self.assertIn(b'Acceptance verified.',Tracker(self.root).file_bytes('done'))
        with self.assertRaisesRegex(TaskError,'nonblank acceptance evidence'):
            done_task(self.root,'G42.1',no_message=True)

    def test_report_and_required_ownership_preserve_historical_exemptions_and_offplan_capture(self):
        self.foundation(); done_task(self.root,'01.01',message='Historical.')
        add_task(self.root,'03.01',title='Idea',disposition='unplanned')
        add_task(self.root,'03.02',title='Rejected',disposition='rejected',reason='Not committing')
        change_milestone(self.root,'add','feature',title='Feature',gate='G42.1',convert_gate=True,ownership='report')
        tracker=Tracker(self.root)
        self.assertEqual(tracker.milestone_status()['ownership']['unowned'],['02.01'])
        self.assertEqual(check_project(tracker,generated=True,strict_evidence=True)['warnings'][0]['code'],'unowned-commitment')
        before=managed(self.root)
        with self.assertRaisesRegex(TaskError,'assign pending commitments'):
            change_milestone(self.root,'edit','feature',ownership='required',dry_run=True)
        self.assertEqual(before,managed(self.root))
        change_milestone(self.root,'edit','feature',items=['02.01'],ownership='required')
        before=managed(self.root)
        with self.assertRaisesRegex(TaskError,'assign pending commitments'):
            add_task(self.root,'04.01',title='Unassigned')
        with self.assertRaisesRegex(TaskError,'assign pending commitments'):
            reopen_task(self.root,'01.01',reason='Renew historical work')
        self.assertEqual(before,managed(self.root))
        add_task(self.root,'04.01',title='Assigned',in_milestone='feature')
        add_task(self.root,'04.02',title='Unplanned',disposition='unplanned')
        add_task(self.root,'04.03',title='Rejected',disposition='rejected',reason='Outside scope')
        initialize(self.root)
        self.assertEqual(Config.load(self.root).delivery['ownership'],'required')
        self.assertEqual(Tracker(self.root).milestone_status()['ownership']['unowned'],[])

    def test_configured_scope_includes_optional_and_uncovered_inspection_is_read_only(self):
        initialize(self.root,optional_groups=['90'])
        for ident in ('90.01','G42.1'): add_task(self.root,ident,title=ident)
        change_milestone(self.root,'add','feature',title='Feature',gate='G42.1',convert_gate=True,ownership='report')
        self.assertEqual(Tracker(self.root).milestone_status()['ownership']['unowned'],['90.01'])
        config=self.root/'queuetie.toml'
        atomic_write(config,config.read_text().replace('ownership = "report"','ownership = "required"'))
        before=managed(self.root); tracker=Tracker(self.root,include_optional=True)
        self.assertFalse(tracker.status('90.01')['selectable'])
        self.assertEqual(tracker.milestone_status()['ownership']['unowned'],['90.01'])
        with self.assertRaisesRegex(TaskError,'assign pending commitments'): tracker.ready_units()
        self.assertEqual(before,managed(self.root))

    def test_membership_refuses_offplan_retired_and_gate_members_and_retirement(self):
        self.foundation(); self.milestone()
        add_task(self.root,'03.01',title='Idea',disposition='unplanned')
        add_task(self.root,'03.02',title='Retire'); remove_tasks(self.root,['03.02'])
        before=managed(self.root)
        for ident in ['03.01','03.02','G42.1']:
            with self.assertRaises(TaskError):
                change_milestone(self.root,'edit','feature',items=['01.01','02.01',ident])
        with self.assertRaisesRegex(TaskError,'unknown milestone member'): remove_tasks(self.root,['01.01'])
        self.assertEqual(before,managed(self.root))

    def test_crlf_modes_custom_paths_boundaries_and_fenced_examples(self):
        self.foundation(PATHS); tracker=Tracker(self.root)
        atomic_write(tracker.config.tasks,tracker.catalogue_text.replace('\n','\r\n'))
        tracker.config.tasks.chmod(0o640)
        self.milestone(description='Café 雪\r\n\r\n```markdown\r\n<!-- milestone: invalid -->\r\n```')
        tracker=Tracker(self.root)
        self.assertNotIn(b'\n',tracker.file_bytes('tasks').replace(b'\r\n',b''))
        self.assertEqual(tracker.config.tasks.stat().st_mode & 0o777,0o640)
        change_sequence(self.root,'add','later',title='Later',description='Separate text.')
        change_milestone(self.root,'edit','feature',description='Revised scope.')
        self.assertEqual(Tracker(self.root).sequences['later'].description,'Separate text.')
        before=managed(self.root)
        with self.assertRaises(TaskError): edit_task(self.root,'01.01',changes={'description':'<!-- milestone: {} -->'})
        self.assertEqual(before,managed(self.root))

    def test_all_legacy_state_schemas_and_prose_heading_read_without_mutation(self):
        self.foundation()
        edit_task(self.root,'01.01',changes={'description':'## Milestone prose — Old heading\n\nRetained prose.'})
        change_state(self.root,'sync'); tracker=Tracker(self.root)
        state=as_schema(tracker.state,2)  # without schema 3+ keys, including 38.02 scope history
        additions={3:{'removed':{},'pending_removal':None},4:{'completions':{},'pending_completion':None},
            5:{'lifecycle':[],'pending_lifecycle':None},6:{'deferral_events':[]},7:{'notes':[]},
            8:{'planning_events':[],'pending_planning':None},9:{'sequence_transfers':[],'pending_transfer':None,
                                                               'sequence_epochs':{'sequences':{},'tasks':{}}}}
        for schema in range(2,10):
            state['schema']=schema; state.update(additions.get(schema,{}))
            atomic_write(tracker.config.state,dumps_state(state)); before=managed(self.root)
            viewed=Tracker(self.root)
            self.assertEqual(viewed.edges,tracker.edges)
            self.assertEqual(viewed.milestones,{})
            self.assertIn('Old heading',viewed.tasks['01.01'].description)
            viewed.status('01.01'); viewed.ready_units(); viewed.milestone_status()
            self.assertEqual(before,managed(self.root))

    def test_retained_transfer_fixtures_and_plymux_keep_legacy_meaning(self):
        for directory in ('sequence_transfer_graph','sequence_transfer_composition'):
            for config in (ROOT/'tests/fixtures'/directory).rglob('queuetie.toml'):
                source=config.parent
                with self.subTest(source=source):
                    before={p:(p.read_bytes(),p.stat().st_mtime_ns) for p in source.iterdir() if p.is_file()}
                    state=decode_state((source/'task-state.json').read_bytes(), 'retained task state')
                    try: tracker=Tracker(source)
                    except TaskError as error:
                        self.assertTrue(any(state.get('pending_'+key) for key in ('transfer','planning','completion','lifecycle','removal')),str(error))
                        self.assertEqual(error.code,'recovery_pending')
                    else: self.assertEqual(tracker.milestones,{})
                    self.assertEqual(before,{p:(p.read_bytes(),p.stat().st_mtime_ns) for p in before})
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            for path in (ROOT/'tests/fixtures/plymux').iterdir():
                if path.is_file(): shutil.copy2(path,root/path.name)
            initialize(root,optional_groups=['13']); before=managed(root)
            self.assertEqual(len(Tracker(root).tasks),391)
            self.assertEqual(before,managed(root))

    def test_publication_failures_keep_native_sync_repair(self):
        self.foundation(); before=managed(self.root)
        with mock.patch('queuetie.operations.atomic_write',side_effect=OSError('before publication')):
            with self.assertRaisesRegex(OSError,'before publication'): self.milestone()
        self.assertEqual(before,managed(self.root))
        def writer(path,text):
            if path.name=='TODO.md': raise OSError('derived view interruption')
            atomic_write(path,text)
        with mock.patch('queuetie.operations.atomic_write',side_effect=writer):
            with self.assertRaisesRegex(OSError,'derived view interruption'): self.milestone()
        self.assertIn('feature',Tracker(self.root).milestones)
        change_state(self.root,'sync')
        self.assertEqual(check_project(Tracker(self.root),generated=True)['result'],'ok')

    def test_compare_ignores_member_order_and_reports_scope_changes(self):
        self.foundation(); self.milestone(); tracker=Tracker(self.root)
        incoming=self.root/'incoming.md'
        raw=tracker.catalogue_text.replace('"01.01", "02.01"','"02.01", "01.01"')
        incoming.write_text(raw)
        self.assertFalse(any(compare_catalogues(tracker,incoming).values()))
        incoming.write_text(raw.replace('## Milestone feature — Feature','## Milestone feature — Revised'))
        self.assertEqual(compare_catalogues(tracker,incoming)['milestone_changes'][0]['milestone'],'feature')

    def test_malformed_and_orphan_metadata_are_refused(self):
        self.foundation(); self.milestone(); text=Tracker(self.root).catalogue_text
        variants=[text.replace('"gate": "G42.1"','"gate": "G42.1", "gate": "G42.1"'),
                  text.replace('"gate": "G42.1"','"unknown": "G42.1"'),
                  text.replace('## Milestone feature — Feature','## Milestone Bad_Name — Feature'),
                  text+'\n<!-- milestone: {} -->\n']
        for variant in variants:
            with self.subTest(text=variant[-100:]), self.assertRaises(TaskError): read_milestones(variant)

    def test_scoped_gates_share_prefix_without_implicit_order_and_dependencies_do_not_transfer_ownership(self):
        self.foundation()
        change_milestone(self.root,'add','interface',title='Interface',items=['01.01'],gate='G42.1',convert_gate=True)
        add_task(self.root,'G42.2',title='Storage acceptance')
        change_milestone(self.root,'add','storage',title='Storage',items=['02.01'],gate='G42.2',convert_gate=True)
        tracker=Tracker(self.root)
        self.assertNotIn('G42.1',tracker.edges['G42.2'])
        self.assertNotIn('G42.2',tracker.edges['G42.1'])
        edit_task(self.root,'01.01',changes={'requires':['02.01']})
        change_milestone(self.root,'edit','interface',requires=['G42.2'])
        self.assertEqual([r['tasks'] for r in Tracker(self.root).ready_units()],[['02.01']])
        done_task(self.root,'02.01',message='Storage implemented.')
        self.assertTrue(Tracker(self.root).status('01.01')['selectable'])
        done_task(self.root,'01.01',message='Interface implemented.')
        self.assertFalse(Tracker(self.root).milestone_status('interface')['gate']['prerequisite_ready'])
        done_task(self.root,'G42.2',message='Storage accepted separately.')
        tracker=Tracker(self.root)
        self.assertTrue(tracker.milestone_status('interface')['gate']['prerequisite_ready'])
        self.assertFalse(tracker.tasks['G42.1'].done)
        self.assertEqual(tracker.status('02.01')['delivery_membership']['milestones'],['storage'])

    def test_ordinary_unit_edits_cannot_split_current_membership(self):
        self.foundation(); self.milestone()
        add_task(self.root,'01.02',title='Outside partner',unit='codec')
        before=managed(self.root)
        with self.assertRaisesRegex(TaskError,'split joint unit'):
            edit_task(self.root,'01.01',changes={'unit':'codec'})
        self.assertEqual(before,managed(self.root))

    def test_policy_edit_preserves_unrelated_configuration_and_recovers_partial_adoption(self):
        self.foundation()
        config=self.root/'queuetie.toml'
        original=config.read_text()+'\n# Keep this unrelated comment.\n'
        atomic_write(config,original)
        def writer(path,text):
            if path.name=='queuetie.toml': raise OSError('policy interruption')
            atomic_write(path,text)
        with mock.patch('queuetie.operations.atomic_write',side_effect=writer):
            with self.assertRaisesRegex(OSError,'policy interruption'):
                self.milestone(ownership='required')
        self.assertEqual(Config.load(self.root).delivery['ownership'],'off')
        self.assertIn('feature',Tracker(self.root).milestones)
        change_milestone(self.root,'edit','feature',ownership='required')
        self.assertTrue(config.read_text().startswith(original.rstrip('\n')))
        change_milestone(self.root,'edit','feature',ownership='report')
        self.assertEqual(Config.load(self.root).delivery['ownership'],'report')

    def test_fresh_planning_without_owner_and_withdrawal_without_membership_consent_are_refused(self):
        from queuetie.disposition_operations import transition_tasks
        self.foundation(); self.milestone(ownership='required')
        add_task(self.root,'03.01',title='Idea',disposition='unplanned')
        before=managed(self.root)
        with self.assertRaisesRegex(TaskError,'assign pending commitments'):
            transition_tasks(self.root,['03.01'],'planned',reason='Fresh commitment',placement={'03.01':'group-only'})
        with self.assertRaisesRegex(TaskError,'off-plan member'):
            transition_tasks(self.root,['01.01'],'unplanned',reason='Withdraw commitment')
        self.assertEqual(before,managed(self.root))
