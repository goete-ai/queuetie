"""Preview real proposals without writing locks, receipts, journal entries or drafts."""
from contextlib import redirect_stdout, redirect_stderr
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock
from queuetie.cli import main
from queuetie.errors import TaskError
from queuetie.operations import initialize, add_task, edit_task, done_task, change_state
from queuetie.sequence_ops import change_sequence
from queuetie.lifecycle import reopen_task, restore_task
from queuetie.removal import remove_tasks
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker


class PreviewTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='queuetie preview ')
        self.addCleanup(self.tmp.cleanup); self.root=Path(self.tmp.name)
        initialize(self.root)
        add_task(self.root, '01.01', title='First', description='Keep handwritten criteria.')
        add_task(self.root, '01.02', title='Second')

    def snapshot(self):
        return {str(p.relative_to(self.root)): (p.read_bytes() if p.is_file() else None, p.stat().st_mtime_ns)
                for p in [self.root,*self.root.rglob('*')]}

    def preview(self, *args, code=0):
        before=self.snapshot()
        with redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err:
            try:r=main(['--root',str(self.root),*args,'--dry-run','--json'])
            except SystemExit as e:r=e.code
        self.assertEqual(r,code,out.getvalue()+err.getvalue())
        self.assertEqual(self.snapshot(),before)
        data=json.loads(out.getvalue() if r==0 else err.getvalue())
        return data['data'] if r==0 else data['error']

    def test_edit_reports_fields_file_names_and_exact_catalogue_diff(self):
        result=self.preview('edit','01.01','--title','Revised','--priority','3','--description','New criteria')
        self.assertEqual(result['fields']['01.01']['priority'], {'before':100,'after':3})
        self.assertIn('- [ ] **01.01 — Revised**',result['catalogue_diff'])
        self.assertEqual([r['path'] for r in result['files']],['TASKS.md','TODO.md'])
        self.assertTrue(result['can_apply']);self.assertTrue(result['revalidate_on_apply'])
        self.assertFalse(result['event_identity_reserved'])
        edit_task(self.root,'01.01',changes={'title':'Revised','priority':3,'description':'New criteria'})
        self.assertEqual(Tracker(self.root).tasks['01.01'].title,'Revised')

    def test_auto_add_candidate_is_not_reserved(self):
        first=self.preview('add','--title','Candidate');second=self.preview('add','--title','Candidate')
        self.assertEqual(first,second);self.assertEqual(first['candidate_id'],'01.03')
        add_task(self.root,title='Another writer')
        applied=add_task(self.root,title='Candidate')
        self.assertEqual(applied.added_task,'01.04')

    def test_noop_edit_reports_no_changed_files(self):
        row=self.preview('edit','01.01','--priority','100')
        self.assertEqual(row['fields'],{});self.assertEqual(row['catalogue_diff'],'')
        self.assertFalse(any(f['changed'] for f in row['files']))

    def test_completion_does_not_publish_an_event_and_reports_message(self):
        row=self.preview('done','01.01','-m','Verified café.')
        self.assertEqual(row['completion'],dict(message='Verified café.\n',message_omitted=False,new_event=True))
        self.assertEqual(row['fields']['01.01']['state'],dict(before='pending',after='done'))
        self.assertNotIn('cycle',row['completion'])
        self.assertFalse(Tracker(self.root).done)
        self.assertEqual(row,self.preview('done','01.01','-m','Verified café.'))

    def test_completion_omission_and_exact_retry_are_explicit(self):
        self.assertTrue(self.preview('done','01.01','--no-message')['completion']['message_omitted'])
        done_task(self.root,'01.01',no_message=True)
        row=self.preview('done','01.01','--no-message')
        self.assertFalse(row['completion']['new_event'])
        self.assertFalse(any(f['changed'] for f in row['files']))
        self.assertEqual(self.preview('done','01.01','-m','Different',code=2)['code'],'conflict')

    def test_valid_dependency_edit_reports_graph_and_readiness(self):
        row=self.preview('edit','01.02','--requires','01.01')
        self.assertEqual(row['dependencies']['added'],[dict(task='01.02',prerequisite='01.01',kind='requires')])
        self.assertIn(dict(task='01.02',before='ready',after='blocked'),row['eligibility_changes'])

    def test_completion_predicts_unlocking_but_not_another_completion(self):
        edit_task(self.root,'01.02',changes={'requires':['01.01']})
        row=self.preview('done','01.01','--no-message')
        self.assertIn(dict(task='01.02',before='blocked',after='ready'),row['eligibility_changes'])
        self.assertNotIn('01.02',row['fields'])

    def test_sequence_add_edit_and_remove_preview_shared_graph_logic(self):
        row=self.preview('add','--sequence','ordered','--title','Ordered','--items','01.02','01.01')
        self.assertEqual(row['sequences']['ordered']['after']['items'],['01.02','01.01'])
        change_sequence(self.root,'add','ordered',title='Ordered',items=['01.02','01.01'])
        row=self.preview('edit','--sequence','ordered','--items','01.01','01.02')
        self.assertTrue(row['dependencies']['added']);self.assertTrue(row['dependencies']['removed'])
        row=self.preview('remove','--sequence','ordered')
        self.assertTrue(row['tasks_preserved']);self.assertTrue(row['done_preserved'])
        self.assertIsNone(row['sequences']['ordered']['after'])

    def test_reopen_affected_decisions_stay_explicit(self):
        change_sequence(self.root,'add','ordered',title='Ordered',items=['01.01','01.02'])
        for ident in ('01.01','01.02'):done_task(self.root,ident,no_message=True)
        row=self.preview('reopen','01.01','--reason','Correction')
        self.assertFalse(row['can_apply']);self.assertEqual(row['required_also'],['01.02'])
        self.assertEqual(row['files'],[])
        row=self.preview('reopen','01.01','--reason','Correction','--also','01.02')
        self.assertEqual(row['tasks'],['01.01','01.02']);self.assertTrue(row['can_apply'])
        self.assertNotIn('DONE.md',[f['path'] for f in row['files']])
        self.assertIsNone(row['operation_id'])

    def test_removed_and_restored_definitions_keep_history(self):
        row=self.preview('remove','01.01');self.assertEqual(row['fields']['01.01']['state']['after'],'removed')
        remove_tasks(self.root,['01.01'])
        row=self.preview('restore','01.01');self.assertEqual(row['fields']['01.01']['state']['after'],'pending')
        self.assertNotIn('DONE.md',[f['path'] for f in row['files']])
        self.assertFalse(self.preview('remove','01.01')['fields'])

    def test_previews_work_without_creating_a_missing_lock(self):
        (self.root/'.task-state.lock').unlink()
        for args in [('add','--title','New'),('edit','01.01','--title','Revised'),('done','01.01','--no-message'),('remove','01.01')]:
            with self.subTest(args=args):self.preview(*args)
        self.assertFalse((self.root/'.task-state.lock').exists())

    def test_missing_project_is_not_created_by_preview(self):
        target=self.root/'absent'
        for op,kwargs in [(add_task,dict(title='New')),(edit_task,dict(ident='01.01',changes={'title':'New'})),
                          (done_task,dict(ident='01.01',no_message=True))]:
            with self.subTest(op=op.__name__):
                with self.assertRaises(TaskError):op(target,dry_run=True,**kwargs)
                self.assertFalse(target.exists())

    def test_invalid_fields_and_cycles_match_the_applying_validator(self):
        for changes in ({'priority':-1},{'requires':['99.99']},{'after':['01.01']}):
            before=self.snapshot()
            with self.assertRaises(TaskError) as preview:
                edit_task(self.root,'01.01',changes=changes,dry_run=True)
            with self.assertRaises(TaskError) as actual:
                edit_task(self.root,'01.01',changes=changes)
            self.assertEqual(str(preview.exception),str(actual.exception))
            self.assertEqual(self.snapshot(),before)

    def test_optional_completion_and_complete_gate_guards_apply_to_preview(self):
        (self.root/'task-policy.json').write_text('{"schema":1,"optional_groups":["90"]}')
        add_task(self.root,'90.01',title='Optional')
        self.assertEqual(self.preview('done','90.01','--no-message',code=2)['code'],'conflict')
        self.preview('done','90.01','--no-message','--include-optional')
        add_task(self.root,'G01.1',title='Gate')
        for ident in ('01.01','01.02','G01.1'):done_task(self.root,ident,no_message=True)
        self.assertEqual(self.preview('add','--title','New child',code=2)['code'],'unmet_prerequisites')

    def test_changed_prerequisites_after_preview_are_revalidated_on_apply(self):
        self.preview('done','01.02','--no-message')
        edit_task(self.root,'01.02',changes={'requires':['01.01']})
        before=self.snapshot()
        with self.assertRaises(TaskError) as error:done_task(self.root,'01.02',no_message=True)
        self.assertEqual(error.exception.code,'unmet_prerequisites');self.assertEqual(self.snapshot(),before)

    def test_preview_does_not_recover_a_pending_completion(self):
        def stop(path,text):
            atomic_write(path,text)
            if path.name=='DONE.md':raise OSError('injected')
        with mock.patch('queuetie.operations.atomic_write',side_effect=stop):
            with self.assertRaises(OSError):done_task(self.root,'01.01',no_message=True)
        for args in [('done','01.01','--no-message'),('edit','01.02','--title','No recovery'),('add','--title','No recovery')]:
            with self.subTest(args=args):self.assertEqual(self.preview(*args,code=2)['code'],'recovery_pending')
        change_state(self.root,'sync')

    def test_editor_is_rejected_before_discovery_or_temporary_draft_creation(self):
        with mock.patch('queuetie.authoring.prepare_editor') as editor, mock.patch('queuetie.cli.discover_root') as discover:
            self.assertEqual(self.preview('edit','01.01','--editor',code=2)['code'],'invalid_arguments')
            self.assertEqual(self.preview('done','01.01','--editor',code=2)['code'],'invalid_arguments')
            editor.assert_not_called();discover.assert_not_called()

    def test_stdin_text_is_read_without_writing_evidence(self):
        with mock.patch('sys.stdin',io.StringIO('Piped criteria')):
            row=self.preview('edit','01.01','--description-file','-')
        self.assertEqual(row['fields']['01.01']['description']['after'],'Piped criteria')
        with mock.patch('sys.stdin',io.StringIO('Piped evidence')):
            row=self.preview('done','01.01','--message-file','-')
        self.assertEqual(row['completion']['message'],'Piped evidence\n')

    def test_custom_paths_and_crlf_are_reported_without_normalizing_originals(self):
        other=self.root/'custom'; initialize(other,paths={'tasks':'planning/WORK.md','todo':'queue/NEXT.md','done':'history/FINISHED.md'})
        add_task(other,'01.01',title='Custom')
        path=other/'planning/WORK.md';path.write_bytes(path.read_bytes().replace(b'\n',b'\r\n'))
        before=self.snapshot();result=edit_task(other,'01.01',changes={'priority':2},dry_run=True).preview
        self.assertEqual(self.snapshot(),before)
        self.assertEqual([f['path'] for f in result['files']],['planning/WORK.md','queue/NEXT.md'])
        self.assertIn('\r\n',result['catalogue_diff'])

    def test_python_preview_does_not_reach_publication_or_exclusive_lock(self):
        with mock.patch('queuetie.operations.state_lock') as lock, mock.patch('queuetie.operations._publish') as publish:
            add_task(self.root,title='Safe',dry_run=True)
            edit_task(self.root,'01.01',changes={'title':'Safe'},dry_run=True)
            lock.assert_not_called();publish.assert_not_called()
        with mock.patch('queuetie.completion.state_lock') as lock, mock.patch('queuetie.completion._publish') as publish:
            done_task(self.root,'01.01',no_message=True,dry_run=True)
            lock.assert_not_called();publish.assert_not_called()


if __name__=='__main__':unittest.main()
