"""Explicit private editor drafts, optimistic revisions, and real writer progress."""
import io
import json
import os
from pathlib import Path
import re
import selectors
import shlex
import shutil
import signal
import subprocess
import sys
import time
from unittest import mock
from queuetie.authoring import prepare_editor
from queuetie.config import Config
from queuetie.errors import TaskError
from queuetie.operations import add_task, edit_task, initialize, done_task
from queuetie.tracker import Tracker
from test_product import ProductCase, ROOT


class AuthoringTests(ProductCase):
    def setUp(self):
        super().setUp()
        self.editor_dir=self.root/'editor bin'; self.editor_dir.mkdir()
        self.editor=self.editor_dir/'fake editor.py'
        shutil.copy2(ROOT/'tests/fake_editor.py',self.editor)
        self.case=self.root/'case with spaces ; $(literal).json'
        self.env=dict(os.environ,PYTHONPATH=str(ROOT/'src'))
        self.env.pop('VISUAL',None)
        self.env['EDITOR']=shlex.join([sys.executable,str(self.editor),str(self.case)])

    def managed(self):
        return {p:(p.read_bytes(),p.stat().st_mtime_ns) for p in Config.load(self.root).managed_paths() if p.exists()}

    def run_editor(self,args,case=None,expected=0,env=None):
        self.case.write_text(json.dumps(case or {}))
        result=subprocess.run([sys.executable,'-m','queuetie',*args,'--editor'],cwd=self.root,
                  env=env or self.env,stdin=subprocess.DEVNULL,text=True,capture_output=True,timeout=45)
        self.assertEqual(result.returncode,expected,result.stdout+result.stderr)
        self.assertNotIn('Traceback',result.stderr)
        if '--json' in args and result.returncode:
            path = json.loads(result.stderr)['error']['details'].get('draft_path')
            if path: self.addCleanup(shutil.rmtree, Path(path).parent, True)
        else:
            match=re.search(r'draft retained at ([^\n]+)',result.stderr)
            if match: self.addCleanup(shutil.rmtree, Path(match[1]).parent, True)
        return result

    def retained(self,result):
        match=re.search(r'draft retained at ([^\n]+)',result.stderr)
        self.assertIsNotNone(match,result.stderr)
        return Path(match[1])

    def start_blocked(self,args,text):
        ready=self.root/'ready';release=self.root/'release'
        self.case.write_text(json.dumps({'text':text,'ready':str(ready),'release':str(release)}))
        child=subprocess.Popen([sys.executable,'-m','queuetie',*args,'--editor'],cwd=self.root,
                 env=self.env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                 text=True,start_new_session=True)
        def stop():
            release.touch()
            try: child.communicate(timeout=8)
            except subprocess.TimeoutExpired:
                os.killpg(child.pid,signal.SIGKILL);child.communicate()
        self.addCleanup(stop)
        deadline=time.monotonic()+20
        while not ready.exists():
            if child.poll() is not None:
                out,err=child.communicate();self.fail(out+err)
            if time.monotonic()>deadline:self.fail('editor did not reach its barrier')
            time.sleep(0.01)
        return child,release

    def finish_blocked(self,child,release,expected):
        release.touch()
        out,err=child.communicate(timeout=30)
        self.assertEqual(child.returncode,expected,out+err)
        match=re.search(r'draft retained at ([^\n]+)',err)
        if match:self.addCleanup(shutil.rmtree,Path(match[1]).parent,True)
        return out,err

    def test_description_seed_unicode_private_permissions_and_success_cleanup(self):
        self.setup_tasks()
        capture=self.root/'seed.json'
        result=self.run_editor(['edit','01.01','--json'],{'text':'Edited café 雪.\n','capture':str(capture)})
        row=json.loads(result.stdout)['data']
        self.assertEqual(row['description'],'Edited café 雪.')
        info=json.loads(capture.read_text())
        self.assertEqual(info['seed'],'First acceptance criteria.')
        self.assertEqual((info['mode'],info['directory_mode']),(0o600,0o700))
        self.assertFalse(Path(info['argv'][-1]).parent.exists())

    def test_atomic_editor_save_is_accepted(self):
        self.setup_tasks()
        self.run_editor(['edit','01.01'],{'text':'Atomic save.','atomic':True})
        self.assertEqual(Tracker(self.root).tasks['01.01'].description,'Atomic save.')

    def test_unchanged_description_is_byte_and_mtime_noop(self):
        self.setup_tasks();before=self.managed()
        self.run_editor(['edit','01.01'])
        self.assertEqual(before,self.managed())

    def test_empty_editor_description_clears_and_other_fields_still_apply(self):
        self.setup_tasks()
        self.run_editor(['edit','01.01','--priority','5'],{'text':''})
        task=Tracker(self.root).tasks['01.01']
        self.assertEqual((task.description,task.metadata['priority']),('',5))

    def test_explicit_editor_without_terminal_can_create_automatic_task(self):
        initialize(self.root)
        row=json.loads(self.run_editor(['add','--title','New task','--json'],{'text':'Authoring without TTY.'}).stdout)['data']
        self.assertEqual((row['task'],row['description']),('01.01','Authoring without TTY.'))

    def test_done_editor_starts_empty_and_preserves_history(self):
        self.setup_tasks();capture=self.root/'seed.json'
        original=(self.root/'DONE.md').read_bytes()
        result=self.run_editor(['done','01.01','--json'],{'text':'Verified café.\n','capture':str(capture)})
        self.assertEqual(json.loads(result.stdout)['data']['task'],'01.01')
        self.assertEqual(json.loads(capture.read_text())['seed'],'')
        self.assertTrue((self.root/'DONE.md').read_bytes().startswith(original))
        self.cli('check','--generated','--strict-evidence')

    def test_empty_completion_fails_and_keeps_private_draft(self):
        self.setup_tasks();before=self.managed()
        result=self.run_editor(['done','01.01'],{'text':' \n'},expected=2)
        self.assertEqual(before,self.managed())
        self.assertIn('nonempty',result.stderr)
        self.assertEqual(self.retained(result).read_text(),' \n')

    def test_missing_editor_setting_is_explicit_and_never_selects_default(self):
        self.setup_tasks();before=self.managed();env=dict(self.env)
        env.pop('EDITOR',None);env.pop('VISUAL',None)
        result=self.run_editor(['edit','01.01'],env=env,expected=2)
        self.assertIn('set VISUAL or EDITOR',result.stderr)
        self.assertNotIn('draft retained',result.stderr)
        self.assertEqual(before,self.managed())

    def test_visual_precedes_editor_without_shell_interpolation(self):
        self.setup_tasks();env=dict(self.env,VISUAL=self.env['EDITOR'],EDITOR='not-a-command')
        self.run_editor(['edit','01.01'],{'text':'Literal ; $(touch sentinel) **Markdown**'},env=env)
        self.assertFalse((self.root/'sentinel').exists())
        self.assertIn('$(touch sentinel)',Tracker(self.root).tasks['01.01'].description)

    def test_editor_stdout_diagnostics_do_not_corrupt_json(self):
        self.setup_tasks()
        result=self.run_editor(['edit','01.01','--json'],{'text':'Updated','stdout':'Editor diagnostic'})
        self.assertEqual(json.loads(result.stdout)['data']['description'],'Updated')
        self.assertIn('Editor diagnostic',result.stderr)

    def test_failure_and_cancel_preserve_draft_without_publishing(self):
        self.setup_tasks()
        for code in (1,130):
            with self.subTest(exit=code):
                before=self.managed()
                result=self.run_editor(['edit','01.01'],{'text':'Keep this work.','exit':code},expected=2)
                self.assertEqual(before,self.managed())
                self.assertEqual(self.retained(result).read_text(),'Keep this work.')
                self.assertIn(f'status {code}',result.stderr)

    def test_missing_executable_and_malformed_command_report_clean_errors(self):
        self.setup_tasks();before=self.managed()
        for value in ('/no/such/editor', "'unclosed", "''"):
            with self.subTest(value=value):
                self.run_editor(['edit','01.01'],env=dict(self.env,EDITOR=value),expected=2)
                self.assertEqual(before,self.managed())

    def test_invalid_editor_output_and_nonregular_files_do_not_publish(self):
        self.setup_tasks()
        cases=[{'hex':'ff'}, {'text':'text\0NUL'}, {'text':'<!-- task: {} -->'},
               {'symlink':str(self.root/'TASKS.md')},{'fifo':True},{'delete':True}]
        for case in cases:
            with self.subTest(case=case):
                before=self.managed()
                self.run_editor(['edit','01.01'],case,expected=2)
                self.assertEqual(before,self.managed())

    def test_conflicting_input_flags_reject_before_editor_invocation(self):
        self.setup_tasks();capture=self.root/'should-not-exist'
        for args in (['edit','01.01','--description','Conflict'],
                     ['add','--title','Conflict','--description-file','-'],
                     ['done','01.01','--no-message'],['done','01.01','-m','Conflict']):
            self.run_editor(args,{'capture':str(capture)},expected=2)
        self.assertFalse(capture.exists())

    def test_missing_arguments_never_launch_editor_implicitly(self):
        self.setup_tasks();self.case.write_text(json.dumps({'text':'Not invoked'}))
        before=self.managed()
        for args in (['done','01.01'],['edit','01.01']):
            p=subprocess.run([sys.executable,'-m','queuetie',*args],env=self.env,cwd=self.root,
                            text=True,capture_output=True,timeout=10)
            self.assertEqual(p.returncode,2)
        self.assertEqual(before,self.managed())

    def test_unknown_and_completed_targets_refuse_before_launch(self):
        self.setup_tasks();done_task(self.root,'01.01',message='Original.')
        capture=self.root/'no-seed'
        for args in (['edit','99.99'],['done','01.01'],['add','01.02','--title','Duplicate']):
            self.run_editor(args,{'capture':str(capture)},expected=2)
        self.assertFalse(capture.exists())

    def test_sequence_description_editor_uses_same_publication_path(self):
        self.cli('init')
        self.run_editor(['add','--sequence','work','--title','Work'],{'text':'Sequence draft'})
        self.run_editor(['edit','--sequence','work'],{'text':'Updated sequence'})
        self.assertEqual(Tracker(self.root).sequences['work'].description,'Updated sequence')
        self.cli('check','--generated')

    def test_unrelated_writer_progresses_and_its_update_is_preserved(self):
        self.setup_tasks()
        child,release=self.start_blocked(['edit','01.01'],'Authoring target.')
        self.cli('edit','01.02','--title','Concurrent title')
        self.finish_blocked(child,release,0)
        tracker=Tracker(self.root)
        self.assertEqual(tracker.tasks['01.01'].description,'Authoring target.')
        self.assertEqual(tracker.tasks['01.02'].title,'Concurrent title')

    def test_concurrent_target_edit_refuses_and_retains_authored_text(self):
        self.setup_tasks()
        child,release=self.start_blocked(['edit','01.01'],'Unsaved authoring.')
        self.cli('edit','01.01','--priority','7')
        _,err=self.finish_blocked(child,release,2)
        self.assertIn('target changed',err)
        task=Tracker(self.root).tasks['01.01']
        self.assertEqual((task.description,task.metadata['priority']),('First acceptance criteria.',7))
        path=Path(re.search(r'draft retained at ([^\n]+)',err)[1])
        self.assertEqual(path.read_text(),'Unsaved authoring.')

    def test_completion_then_reopen_detects_aba_even_with_same_task_body(self):
        self.setup_tasks()
        original=Tracker(self.root).tasks['01.01'].body
        child,release=self.start_blocked(['edit','01.01'],'Must not overwrite new lifecycle.')
        self.cli('done','01.01','--no-message')
        self.cli('reopen','01.01','--reason','Reconsider while editor open')
        self.assertEqual(original,Tracker(self.root).tasks['01.01'].body)
        _,err=self.finish_blocked(child,release,2)
        self.assertIn('target changed',err)

    def test_new_auto_task_allocates_after_editor_not_before(self):
        initialize(self.root)
        child,release=self.start_blocked(['add','--title','Authored','--json'],'Description.')
        self.cli('add','--title','Arrived first')
        out,_=self.finish_blocked(child,release,0)
        self.assertEqual(json.loads(out)['data']['task'],'01.02')
        self.assertEqual(len(Tracker(self.root).tasks),2)

    def test_done_conflict_does_not_append_another_completion(self):
        self.setup_tasks()
        child,release=self.start_blocked(['done','01.01'],'Editor claim.')
        self.cli('done','01.01','-m','Concurrent claim.')
        journal=(self.root/'DONE.md').read_bytes()
        _,err=self.finish_blocked(child,release,2)
        self.assertIn('target changed',err)
        self.assertEqual(journal,(self.root/'DONE.md').read_bytes())

    def test_policy_or_config_change_refuses_editor_publication(self):
        self.setup_tasks()
        child,release=self.start_blocked(['edit','01.01'],'Do not apply after rebinding.')
        path=self.root/'queuetie.toml';path.write_text(path.read_text()+'\n# concurrent config update\n')
        _,err=self.finish_blocked(child,release,2)
        self.assertIn('configuration or policy changed',err)
        self.assertEqual(Tracker(self.root).tasks['01.01'].description,'First acceptance criteria.')

    def test_revision_cannot_be_reused_for_another_target(self):
        self.setup_tasks()
        self.case.write_text(json.dumps({'text':'Draft'}))
        with mock.patch.dict(os.environ,self.env,clear=True):
            draft=prepare_editor(self.root,'edit','01.01')
        self.addCleanup(draft.discard)
        with self.assertRaisesRegex(TaskError,'different operation or target'):
            edit_task(self.root,'01.02',changes={'description':draft.text},expected_revision=draft.revision)

    def test_keyboard_interrupt_retains_draft_with_clean_error(self):
        self.setup_tasks()
        real_run = subprocess.run
        def interrupt_editor(argv, *args, **kwargs):
            if argv[0] == 'git':
                return real_run(argv, *args, **kwargs)
            raise KeyboardInterrupt
        with mock.patch.dict(os.environ,self.env,clear=True),mock.patch('queuetie.authoring.subprocess.run',side_effect=interrupt_editor):
            with self.assertRaisesRegex(TaskError,'editor cancelled.*draft retained') as error:
                prepare_editor(self.root,'edit','01.01')
        path=Path(re.search(r'draft retained at ([^\n]+)',str(error.exception))[1])
        self.addCleanup(shutil.rmtree,path.parent,True)
        self.assertEqual(path.read_text(),'First acceptance criteria.')

    def test_published_update_with_cleanup_failure_reports_success_and_warning(self):
        from contextlib import redirect_stdout, redirect_stderr
        from queuetie.cli import main
        self.setup_tasks()
        self.case.write_text(json.dumps({'text':'Published despite cleanup error.'}))
        with mock.patch.dict(os.environ,self.env,clear=True):
            draft=prepare_editor(self.root,'edit','01.01')
        self.addCleanup(draft.discard)
        with mock.patch('queuetie.authoring.prepare_editor',return_value=draft), \
             mock.patch.object(draft,'discard',side_effect=OSError('cleanup unavailable')), \
             redirect_stdout(io.StringIO()) as out,redirect_stderr(io.StringIO()) as err:
            result=main(['--root',str(self.root),'edit','01.01','--editor','--json'])
        self.assertEqual(result,0)
        self.assertEqual(json.loads(out.getvalue())['data']['description'],'Published despite cleanup error.')
        self.assertIn('update published, but draft cleanup failed',err.getvalue())
        self.assertTrue(draft.path.exists())

    def test_interrupted_editor_completion_recovers_without_original_draft(self):
        from contextlib import redirect_stdout, redirect_stderr
        from queuetie.cli import main
        from queuetie.storage import atomic_write
        self.setup_tasks()
        self.case.write_text(json.dumps({'text':'Durable editor completion.'}))
        with mock.patch.dict(os.environ,self.env,clear=True):
            draft=prepare_editor(self.root,'done','01.01')
        self.addCleanup(shutil.rmtree,draft.path.parent,True)
        def writer(path,text):
            atomic_write(path,text)
            if path.name=='DONE.md':raise OSError('injected after journal publication')
        with mock.patch('queuetie.authoring.prepare_editor',return_value=draft), \
             mock.patch('queuetie.operations.atomic_write',side_effect=writer), \
             redirect_stdout(io.StringIO()),redirect_stderr(io.StringIO()) as err:
            result=main(['--root',str(self.root),'done','01.01','--editor'])
        self.assertEqual(result,2)
        self.assertIn('draft retained',err.getvalue())
        self.assertEqual(draft.path.read_text(),'Durable editor completion.')
        draft.discard()
        self.cli('sync')
        self.assertIn('01.01',Tracker(self.root).done)
        self.assertEqual((self.root/'DONE.md').read_text().count('Durable editor completion.'),1)
        self.cli('check','--generated','--strict-evidence')

    def test_remove_restore_same_identity_invalidates_captured_editor_revision(self):
        from queuetie.removal import remove_tasks
        from queuetie.lifecycle import restore_task
        self.setup_tasks()
        self.case.write_text(json.dumps({'text':'Stale draft after restoration.'}))
        with mock.patch.dict(os.environ,self.env,clear=True):
            draft=prepare_editor(self.root,'edit','01.01')
        self.addCleanup(draft.discard)
        remove_tasks(self.root,['01.01']);restore_task(self.root,'01.01')
        before=self.managed()
        with self.assertRaisesRegex(TaskError,'target changed'):
            edit_task(self.root,'01.01',changes={'description':draft.text},expected_revision=draft.revision)
        self.assertEqual(before,self.managed())

    def test_sequence_membership_edit_invalidates_its_editor_revision(self):
        from queuetie.sequence_ops import change_sequence
        self.setup_tasks()
        change_sequence(self.root,'add','work',title='Work',items=['01.01'])
        self.case.write_text(json.dumps({'text':'Stale sequence text.'}))
        with mock.patch.dict(os.environ,self.env,clear=True):
            draft=prepare_editor(self.root,'edit','work',sequence=True)
        self.addCleanup(draft.discard)
        change_sequence(self.root,'edit','work',items=['01.01','01.02'])
        before=self.managed()
        with self.assertRaisesRegex(TaskError,'target changed'):
            change_sequence(self.root,'edit','work',description=draft.text,expected_revision=draft.revision)
        self.assertEqual(before,self.managed())

    def test_cli_interrupt_before_editor_returns_130_without_publication(self):
        from contextlib import redirect_stdout, redirect_stderr
        from queuetie.cli import main
        self.setup_tasks();before=self.managed()
        with mock.patch('queuetie.authoring.prepare_editor',side_effect=KeyboardInterrupt), \
             redirect_stdout(io.StringIO()),redirect_stderr(io.StringIO()) as err:
            code=main(['--root',str(self.root),'edit','01.01','--editor'])
        self.assertEqual(code,130)
        self.assertIn('interrupted',err.getvalue())
        self.assertEqual(before,self.managed())

    def test_json_error_preserves_editor_diagnostics_without_corrupting_protocol(self):
        self.setup_tasks()
        capture = self.root/'diagnostic-seed.json'
        self.case.write_text(json.dumps({'text': ' \n', 'stdout': 'Editor diagnostic café',
                                        'capture': str(capture)}))
        result = subprocess.run([sys.executable, '-m', 'queuetie', 'done', '01.01', '--editor', '--json'],
                                cwd=self.root, env=self.env, text=True, capture_output=True, timeout=30)
        draft = Path(json.loads(capture.read_text())['argv'][-1])
        self.addCleanup(shutil.rmtree, draft.parent, True)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, '')
        error = json.loads(result.stderr)['error']
        self.assertEqual(error['details']['draft_path'], str(draft))
        output = Path(error['details']['editor_output_path'])
        self.assertIn('Editor diagnostic café', output.read_text())
        self.assertEqual(output.stat().st_mode & 0o777, 0o600)
        self.assertNotIn('01.01', Tracker(self.root).done)

    def test_json_editor_validation_reports_identity_codes_before_draft_creation(self):
        self.setup_tasks()
        for argv, expected in [(['edit', '99.99'], 'unknown_identity'),
                               (['add', '01.01', '--title', 'Duplicate'], 'conflict')]:
            result = self.run_editor([*argv, '--json'], expected=2)
            error = json.loads(result.stderr)['error']
            self.assertEqual(error['code'], expected)
            self.assertNotIn('draft_path', error['details'])
