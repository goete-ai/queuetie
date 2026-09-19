"""Restore retains task identity and original bytes without reviving old work state."""
import json
import os
from pathlib import Path
import subprocess
import sys
from queuetie.lifecycle import reopen_task, restore_task
from queuetie.operations import initialize, add_task, done_task, change_state, edit_task
from queuetie.removal import remove_tasks
from queuetie.sequence_ops import change_sequence
from queuetie.tracker import Tracker
from queuetie.errors import TaskError
from test_product import ProductCase, ROOT
from test_workflow import CatalogueCase, task


class RestoreTests(ProductCase):
    def test_pending_unicode_crlf_round_trip_preserves_every_catalogue_byte(self):
        self.setup_tasks();edit_task(self.root,'01.01',changes={'title':'Café — 再開','description':'Keep\n\n#### Prose\nαβγ\n'})
        path=self.root/'TASKS.md';path.write_bytes(path.read_bytes().replace(b'\n',b'\r\n'))
        expected=path.read_bytes();journal=(self.root/'DONE.md').read_bytes()
        change_state(self.root,'select',ident='01.02',reason='Continue independent work')
        selected=Tracker(self.root).state['current']
        remove_tasks(self.root,['01.01'])
        restored,report=restore_task(self.root,'01.01',reason='Accidental retirement')
        self.assertEqual(path.read_bytes(),expected)
        self.assertFalse(restored.tasks['01.01'].done)
        self.assertEqual(restored.state['current'],selected)
        self.assertEqual((self.root/'DONE.md').read_bytes(),journal)
        self.assertNotIn('01.01',restored.state['removed'])
        self.assertEqual([e['operation'] for e in restored.state['lifecycle']],['remove','restore'])
        self.assertIsNotNone(restored.state['lifecycle'][0]['operation_id'])
        self.cli('check','--generated')

    def test_completed_restore_keeps_journal_and_same_cycle_identity(self):
        self.setup_tasks();done_task(self.root,'01.01',message='Actually checked.')
        before=Tracker(self.root);journal=(self.root/'DONE.md').read_bytes()
        remove_tasks(self.root,['01.01'],allow_done=True)
        restored,_=restore_task(self.root,'01.01')
        self.assertTrue(restored.tasks['01.01'].done)
        self.assertEqual(restored.state['completions'],before.state['completions'])
        self.assertEqual((self.root/'DONE.md').read_bytes(),journal)
        self.cli('check','--generated','--strict-evidence')

    def test_restoration_does_not_implicitly_recreate_removed_sequence_membership(self):
        self.setup_tasks()
        change_sequence(self.root,'add','order',title='Order',items=['01.01','01.02'])
        change_sequence(self.root,'edit','order',items=['01.02'])
        remove_tasks(self.root,['01.01']);restore_task(self.root,'01.01')
        tracker=Tracker(self.root)
        self.assertNotIn('01.01',tracker.sequence_membership)
        self.assertEqual(tracker.sequences['order'].items,('01.02',))
        change_sequence(self.root,'edit','order',items=['01.01','01.02'])

    def test_retired_dependency_must_be_restored_first_not_silently_deleted(self):
        self.setup_tasks();edit_task(self.root,'01.02',changes={'requires':['01.01']})
        remove_tasks(self.root,['01.01','01.02']);before=self.files()
        self.cli('restore','01.02',expected=2)
        self.assertEqual(before,self.files())
        self.cli('restore','01.01');self.cli('restore','01.02')
        self.assertEqual(Tracker(self.root).tasks['01.02'].metadata['requires'],['01.01'])

    def test_completed_restore_refuses_now_unfinished_prerequisite(self):
        self.setup_tasks();edit_task(self.root,'01.02',changes={'requires':['01.01']})
        for ident in ('01.01','01.02'):done_task(self.root,ident,message='Checked')
        remove_tasks(self.root,['01.02'],allow_done=True)
        reopen_task(self.root,'01.01',reason='Regression');before=self.files()
        error=self.cli('restore','01.02',expected=2)
        self.assertIn('completed claim',error.stderr)
        self.assertEqual(before,self.files())
        done_task(self.root,'01.01',message='Fixed');self.cli('restore','01.02')

    def test_restoring_pending_member_cannot_inherit_a_gate_completed_while_absent(self):
        self.setup_tasks();remove_tasks(self.root,['01.01'])
        done_task(self.root,'01.02',message='Checked');add_task(self.root,'G01.1',title='Accept group')
        done_task(self.root,'G01.1',message='Accepted remaining scope')
        before=self.files();error=self.cli('restore','01.01',expected=2)
        self.assertIn('completed gate',error.stderr);self.assertEqual(before,self.files())
        self.cli('reopen','G01.1','--reason','Restore the original scope')
        self.cli('restore','01.01');self.cli('check','--generated')

    def test_missing_duplicate_or_edited_retirement_marker_is_never_overwritten(self):
        self.setup_tasks();remove_tasks(self.root,['01.01'])
        path=self.root/'TASKS.md';original=path.read_text()
        variants=[original.replace('<a id="todo-01-01"></a>',''),
                  original+'\n<a id="todo-01-01"></a>\n',
                  original.replace('definition retained in task state','handwritten correction')]
        for text in variants:
            path.write_text(text);before=self.files()
            self.cli('restore','01.01',expected=2);self.assertEqual(before,self.files())
        path.write_text(original);self.cli('restore','01.01')

    def test_retired_identity_collision_and_archive_corruption_fail_without_changes(self):
        self.setup_tasks();original=(self.root/'TASKS.md').read_bytes()
        remove_tasks(self.root,['01.01']);retired=(self.root/'TASKS.md').read_bytes()
        (self.root/'TASKS.md').write_bytes(original);before=self.files()
        self.cli('restore','01.01',expected=2);self.assertEqual(before,self.files())
        (self.root/'TASKS.md').write_bytes(retired)
        path=self.root/'task-state.json';state=json.loads(path.read_text());state['removed']['01.01']['title']='Contradicts definition'
        path.write_text(json.dumps(state));before=self.files()
        self.cli('restore','01.01',expected=2);self.assertEqual(before,self.files())

    def test_retry_preserves_later_edits_and_reason_conflicts_are_errors(self):
        self.setup_tasks();remove_tasks(self.root,['01.01'])
        _,first=restore_task(self.root,'01.01',reason='Recover')
        edit_task(self.root,'01.01',changes={'title':'A later title'})
        before=self.files();_,again=restore_task(self.root,'01.01',reason='Recover')
        self.assertTrue(again['already_applied']);self.assertEqual(first['operation_id'],again['operation_id'])
        self.assertEqual(before,self.files())
        self.cli('restore','01.01','--reason','Different',expected=2)
        self.assertEqual(before,self.files())

    def test_repeated_retirement_restoration_keeps_each_archived_definition(self):
        self.setup_tasks()
        remove_tasks(self.root,['01.01']);restore_task(self.root,'01.01')
        edit_task(self.root,'01.01',changes={'description':'New definition'})
        remove_tasks(self.root,['01.01']);restore_task(self.root,'01.01')
        events=Tracker(self.root).state['lifecycle']
        self.assertEqual([e['operation'] for e in events],['remove','restore','remove','restore'])
        self.assertNotEqual(events[0]['archives']['01.01']['block'],events[2]['archives']['01.01']['block'])
        self.assertIsNotNone(events[2]['operation_id'])
        self.cli('check','--generated')

    def test_optional_identity_can_be_repaired_without_selecting_optional_work(self):
        initialize(self.root,optional_groups=['90']);add_task(self.root,'90.01',title='Optional')
        remove_tasks(self.root,['90.01']);self.cli('restore','90.01')
        tracker=Tracker(self.root);self.assertFalse(tracker.enabled('90.01'));self.assertIsNone(tracker.active())

    def test_unknown_and_never_removed_tasks_are_not_implicit_adds(self):
        self.setup_tasks();before=self.files()
        for ident in ('99.99','01.01'):
            self.cli('restore',ident,expected=2);self.assertEqual(before,self.files())

    def test_read_only_preview_does_not_reinstate_any_definition_or_create_lock(self):
        self.setup_tasks();remove_tasks(self.root,['01.01']);(self.root/'.task-state.lock').unlink()
        before=self.files();data=json.loads(self.cli('restore','01.01','--dry-run','--json').stdout)['data']
        self.assertTrue(data['can_apply']);self.assertIsNone(data['operation_id'])
        self.assertEqual(before,self.files());self.assertFalse((self.root/'.task-state.lock').exists())

    def test_concurrent_same_identity_restores_record_exactly_once(self):
        self.setup_tasks();remove_tasks(self.root,['01.01'])
        env=dict(os.environ,PYTHONPATH=str(ROOT/'src'))
        processes=[subprocess.Popen([sys.executable,'-m','queuetie','--root',str(self.root),'restore','01.01'],
                    env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) for _ in range(3)]
        def cleanup():
            for process in processes:
                if process.poll() is None:process.kill()
                process.communicate(timeout=5)
        self.addCleanup(cleanup)
        for process in processes:
            out,err=process.communicate(timeout=45);self.assertEqual(process.returncode,0,out+err)
        self.assertEqual(sum(e['operation']=='restore' for e in Tracker(self.root).state['lifecycle']),1)

    def test_restoration_respects_custom_paths_with_spaces(self):
        initialize(self.root,paths={'tasks':'planning/My Tasks.md','todo':'queue/Pending.md','done':'history/Journal.md','state':'state/State.json'})
        self.cli('add','01.01','--title','Original');self.cli('done','01.01','-m','Verified')
        journal=(self.root/'history/Journal.md').read_bytes()
        self.cli('remove','01.01','--allow-done');self.cli('restore','01.01')
        self.assertEqual((self.root/'history/Journal.md').read_bytes(),journal)
        self.cli('check','--generated','--strict-evidence')


class RestoreGitTests(CatalogueCase):
    def test_archived_deferral_renewals_and_selections_stay_historical(self):
        self.catalogue(task('01.01'),task('01.02'))
        change_state(self.root,'select',ident='01.01');change_state(self.root,'select',clear=True)
        change_state(self.root,'defer',ident='01.01',reason='Wait',interval=1);self.commit('Other work')
        change_state(self.root,'defer',ident='01.01',reason='Still waiting',interval=8)
        change_state(self.root,'select',ident='01.02',reason='Independent work')
        before=Tracker(self.root).state
        remove_tasks(self.root,['01.01']);restore_task(self.root,'01.01')
        after=Tracker(self.root).state
        self.assertEqual(after['current'],before['current']);self.assertEqual(after['selections'],before['selections'])
        self.assertNotIn('01.01',after['deferrals'])
        self.assertEqual(after['lifecycle'][0]['archives']['01.01']['deferral'],before['deferrals']['01.01'])

    def test_pending_joint_member_cannot_add_missing_prerequisites_to_completed_peer(self):
        from queuetie.operations import initialize, add_task, done_task
        # This class has a real Git fixture but no project catalogue yet.
        initialize(self.root)
        add_task(self.root,'02.01',title='Provider');done_task(self.root,'02.01',message='Provider passed')
        add_task(self.root,'01.01',title='Pending joint member',unit='pair',requires=['02.01'])
        add_task(self.root,'01.02',title='Completed joint peer',unit='pair')
        done_task(self.root,'01.02',message='Peer passed')
        remove_tasks(self.root,['01.01']);reopen_task(self.root,'02.01',reason='Provider regression')
        before=self.snapshot()
        with self.assertRaisesRegex(TaskError,'completed claim'):restore_task(self.root,'01.01')
        self.assertEqual(before,self.snapshot())
