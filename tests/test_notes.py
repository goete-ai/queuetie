"""Progress notes preserve state authority, history identity, and uncertain retries."""
from __future__ import annotations
from copy import deepcopy
import io
import json
import os
from pathlib import Path
import subprocess
import sys
from unittest import mock

from queuetie.errors import TaskError
from queuetie.lifecycle import reopen_task, restore_task
from queuetie.notes import note_task
from queuetie.operations import add_task, change_state, done_task, edit_task, initialize
from queuetie.removal import remove_tasks
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker
from disposition_storage_support import as_schema, legacy_state
from test_product import ProductCase, ROOT


class NoteCase(ProductCase):
    def note(self, message='Investigated café input.', ident='01.01', **kw):
        return note_task(self.root, ident, message=message, **kw)

    def history(self, ident='01.01'):
        return Tracker(self.root).status(ident, history=True)['history']

    def piped(self, args, data):
        return subprocess.run([sys.executable, '-m', 'queuetie', *args], cwd=self.root,
                              env=dict(os.environ, PYTHONPATH=str(ROOT/'src')),
                              input=data, capture_output=True, timeout=30)


class NoteTests(NoteCase):
    def test_note_changes_only_state_keeps_definition_selection_waiting_and_journal(self):
        self.setup_tasks()
        legacy_state(self.root)  # a project from before scope history (38.02)
        change_state(self.root, 'defer', ident='01.02', reason='Wait')
        change_state(self.root, 'select', ident='01.01')
        before = self.files(); previous = Tracker(self.root)
        tracker, result = self.note()
        self.assertEqual(tracker.state['schema'], 7)
        self.assertEqual({p for p in before if before[p] != self.files()[p]}, {'task-state.json'})
        for field in previous.state:
            if field != 'schema':
                self.assertEqual(previous.state[field], tracker.state[field], field)
        self.assertEqual(result['note']['operation'], 'note')
        self.assertFalse(result['note']['completion_evidence'])
        self.assertEqual(tracker.done, set())
        self.assertEqual(result['note']['head'], None)
        self.assertEqual(result['note']['provenance'], 'no-git')
        self.assertEqual(self.history()[0], result['note'])
        self.cli('check', '--generated', '--strict-evidence')

    def test_repeat_identical_unkeyed_text_is_two_distinct_observations(self):
        self.setup_tasks()
        first = self.note()[1]['note']; second = self.note()[1]['note']
        self.assertEqual(first['digest'], second['digest'])
        self.assertNotEqual(first['operation_id'], second['operation_id'])
        self.assertEqual([e['operation'] for e in self.history()], ['note', 'note'])

    def test_keyed_retry_is_byte_and_mtime_idempotent_even_with_trailing_newlines(self):
        self.setup_tasks()
        first = self.note(message='Observation\r\n\r\n', request_id='work:01')[1]
        before = self.files()
        second = self.note(message='Observation\n', request_id='work:01')[1]
        self.assertFalse(first['already_recorded']); self.assertTrue(second['already_recorded'])
        self.assertEqual(first['note'], second['note'])
        self.assertEqual(before, self.files())

    def test_key_collision_cannot_retarget_or_change_message(self):
        self.setup_tasks(); self.note(request_id='shared')
        for kwargs in ({'message':'Changed'}, {'ident':'01.02'}):
            with self.subTest(kwargs=kwargs):
                before = self.files()
                with self.assertRaises(TaskError) as raised:
                    self.note(request_id='shared', **kwargs)
                self.assertEqual(raised.exception.code, 'conflict')
                self.assertEqual(before, self.files())

    def test_inline_file_and_stdin_share_utf8_normalization(self):
        self.setup_tasks()
        message = '  Reviewed λ and café.\r\nSecond line.\r\n'
        source = self.root/'progress.md'; source.write_bytes(message.encode())
        self.cli('note','01.01','-m',message)
        self.cli('note','01.01','--message-file',str(source))
        result = self.piped(['note','01.01','--message-file','-','--json'],message.encode())
        self.assertEqual(result.returncode,0,result.stderr)
        events=self.history(); self.assertEqual(len(events),3)
        self.assertTrue(all(e['message']==message.rstrip('\r\n')+'\n' for e in events))

    def test_dot_dash_is_a_real_filename(self):
        self.setup_tasks(); (self.root/'-').write_text('File, not stdin.\n')
        self.cli('note','01.01','--message-file','./-')
        self.assertEqual(self.history()[0]['message'],'File, not stdin.\n')

    def test_missing_blank_nul_surrogate_and_reserved_messages_fail_without_publication(self):
        self.setup_tasks()
        for value in ('', ' \t\n', 'a\0b', '\ud800', '<!-- task-completion: fake -->',
                      '<a id="todo-01-01"></a>', '## 01.01 — Pretend evidence'):
            with self.subTest(value=repr(value)):
                before=self.files()
                with self.assertRaises(TaskError): self.note(message=value)
                self.assertEqual(before,self.files())
        with self.assertRaises(TaskError): note_task(self.root,'01.01')
        with self.assertRaises(TaskError): note_task(self.root, [], message='Not an identity')
        with self.assertRaises(TaskError): note_task(self.root,'01.01',message='x',message_file='-')

    def test_fenced_structural_examples_are_inert_text(self):
        self.setup_tasks()
        text='Example:\n```markdown\n<!-- task-completion: fake -->\n## 01.01 — Example\n```\n'
        self.note(message=text)
        self.assertEqual(self.history()[0]['message'],text)
        self.cli('check','--generated','--strict-evidence')

    def test_bad_utf8_and_missing_files_are_clean_json_errors(self):
        self.setup_tasks(); before=self.files()
        result=self.piped(['note','01.01','--message-file','-','--json'],b'\xff')
        self.assertEqual(result.returncode,2); self.assertFalse(result.stdout)
        self.assertEqual(json.loads(result.stderr)['error']['code'],'invalid_data')
        result=self.cli('note','01.01','--message-file','missing','--json',expected=2)
        self.assertEqual(json.loads(result.stderr)['error']['code'],'io_error')
        self.assertEqual(before,self.files())

    def test_closed_stdin_is_clean_io_error(self):
        self.setup_tasks(); before=self.files()
        env=dict(os.environ,PYTHONPATH=str(ROOT/'src'))
        result=subprocess.run([sys.executable,'-c',
            "import os; os.close(0); from queuetie.cli import main; raise SystemExit(main(['note','01.01','--message-file','-','--json']))"],
            env=env,cwd=self.root,text=True,capture_output=True,timeout=30)
        self.assertEqual(result.returncode,2,result.stderr)
        self.assertEqual(json.loads(result.stderr)['error']['code'],'io_error')
        self.assertEqual(before,self.files())

    def test_managed_paths_and_hardlink_inputs_are_rejected(self):
        self.setup_tasks(); alias=self.root/'linked.md'; os.link(self.root/'TASKS.md',alias)
        for name in ('TASKS.md','DONE.md','TODO.md','task-state.json','queuetie.toml','linked.md'):
            before=self.files()
            self.cli('note','01.01','--message-file',name,expected=2)
            self.assertEqual(before,self.files())

    def test_unknown_and_retired_targets_reject_new_notes(self):
        self.setup_tasks(); remove_tasks(self.root,['01.01'])
        for ident in ('99.99','01.01'):
            before=self.files()
            result=self.cli('note',ident,'-m','No new identity','--json',expected=2)
            self.assertEqual(json.loads(result.stderr)['error']['code'],
                             'unknown_identity' if ident=='99.99' else 'conflict')
            self.assertEqual(before,self.files())

    def test_existing_request_replays_through_retirement_restoration_and_reopening(self):
        self.setup_tasks(); first=self.note(request_id='persistent')[1]['note']
        done_task(self.root,'01.01',no_message=True)
        reopen_task(self.root,'01.01',reason='More work')
        remove_tasks(self.root,['01.01'])
        before=self.files(); self.assertEqual(first,self.note(request_id='persistent')[1]['note'])
        self.assertEqual(before,self.files())
        restore_task(self.root,'01.01')
        self.assertEqual(first,self.note(request_id='persistent')[1]['note'])
        self.assertEqual(len(Tracker(self.root).state['notes']),1)

    def test_completed_blocked_optional_and_deferred_tasks_accept_observations(self):
        self.setup_tasks()
        done_task(self.root,'01.01',message='Verified')
        self.note()
        add_task(self.root,'01.03',title='Pending dependency')
        edit_task(self.root,'01.02',changes={'requires':['01.03']})
        self.note(ident='01.02')
        change_state(self.root,'defer',ident='01.03',reason='Waiting'); self.note(ident='01.03')
        (self.root/'task-policy.json').write_text('{"schema":1,"optional_groups":["90"]}\n')
        add_task(self.root,'90.01',title='Excluded optional work')
        self.note(ident='90.01')
        self.assertTrue(self.history()[1]['complete_at_recording'])
        self.assertFalse(Tracker(self.root).enabled('90.01'))
        self.assertEqual(Tracker(self.root).done,{'01.01'})
        self.cli('sync'); self.cli('check','--generated','--strict-evidence')

    def test_note_cannot_supply_missing_completion_evidence(self):
        self.setup_tasks()
        path=self.root/'TASKS.md'; path.write_bytes(path.read_bytes().replace(b'[ ] **01.01',b'[x] **01.01'))
        change_state(self.root,'sync')
        self.note(message='This observation does not certify completion.')
        check=json.loads(self.cli('check','--json').stdout)['data']
        self.assertEqual([w['task'] for w in check['warnings']],['01.01'])
        self.cli('check','--strict-evidence',expected=2)

    def test_history_order_survives_same_second_and_backwards_clock(self):
        self.setup_tasks()
        from datetime import datetime, timezone
        with mock.patch('queuetie.notes.datetime') as clock:
            clock.now.return_value=datetime(2030,1,1,tzinfo=timezone.utc)
            self.note(message='First')
            done_task(self.root,'01.01',message='Repeated completion')
            self.note(message='After completion')
            reopen_task(self.root,'01.01',reason='Revisit')
            clock.now.return_value=datetime(2000,1,1,tzinfo=timezone.utc)
            self.note(message='After reopen')
            done_task(self.root,'01.01',message='Repeated completion')
            remove_tasks(self.root,['01.01'],allow_done=True)
            restore_task(self.root,'01.01')
            self.note(message='After restore')
        history=self.history()
        self.assertEqual([e['operation'] for e in history],
                         ['note','done','note','reopen','note','done','remove','restore','note'])
        self.assertEqual([e['message'].strip() for e in history if e['operation']=='note'],
                         ['First','After completion','After reopen','After restore'])
        self.assertNotEqual(history[1]['cycle'],history[5]['cycle'])

    def test_every_other_mutation_preserves_notes_and_schema(self):
        self.setup_tasks(); legacy_state(self.root); self.note(); saved=deepcopy(Tracker(self.root).state['notes'])
        calls=[lambda: change_state(self.root,'defer',ident='01.01',reason='Wait'),
               lambda: change_state(self.root,'undefer',ident='01.01'),
               lambda: edit_task(self.root,'01.02',changes={'title':'Changed'}),
               lambda: done_task(self.root,'01.01',no_message=True),
               lambda: reopen_task(self.root,'01.01',reason='Fix'),
               lambda: remove_tasks(self.root,['01.01']),
               lambda: restore_task(self.root,'01.01'),
               lambda: change_state(self.root,'sync'), lambda: initialize(self.root)]
        for call in calls:
            call(); state=Tracker(self.root).state
            # Removal and restore change membership, which starts scope history (38.02).
            self.assertEqual(state['schema'],11 if 'scope_history' in state else 7); self.assertEqual(state['notes'],saved)
        self.cli('check','--generated','--strict-evidence')

    def test_readers_preview_and_same_key_retry_do_not_create_lock_files(self):
        self.setup_tasks(); (self.root/'.task-state.lock').unlink()
        before=self.files()
        for args in (('status','01.01','--history'),('check','--generated'),
                     ('note','01.01','-m','Preview','--dry-run','--json')):
            self.cli(*args); self.assertFalse((self.root/'.task-state.lock').exists())
            self.assertEqual(before,self.files())
        self.note(request_id='preview')
        before=self.files()
        result=self.cli('note','01.01','-m','Investigated café input.','--request-id','preview','--dry-run','--json')
        preview=json.loads(result.stdout)['data']
        self.assertFalse(preview['note']['new_event']); self.assertEqual(preview['files'],[])
        self.assertEqual(before,self.files())

    def test_preview_shows_text_and_state_only_then_apply_revalidates(self):
        self.setup_tasks(); before=self.files()
        result=self.cli('note','01.01','-m','Observe','--request-id','preview','--dry-run','--json')
        p=json.loads(result.stdout)['data']
        self.assertEqual(p['files'],[dict(path='task-state.json',changed=True)])
        self.assertEqual(p['fields'],{}); self.assertEqual(p['eligibility_changes'],[])
        self.assertEqual(p['note']['message'],'Observe\n')
        self.assertFalse(p['event_identity_reserved']); self.assertEqual(before,self.files())
        self.note(message='Different intent', request_id='preview')
        self.cli('note','01.01','-m','Observe','--request-id','preview',expected=2)

    def test_note_publication_failure_before_and_after_replace_retries_once(self):
        for after in (False,True):
            with self.subTest(after=after):
                root=self.root/str(after); initialize(root); add_task(root,'01.01',title='One')
                def fail(path,text):
                    if after: atomic_write(path,text)
                    raise OSError('injected publication interruption')
                with mock.patch('queuetie.operations.atomic_write',side_effect=fail):
                    with self.assertRaises(OSError) as raised:
                        note_task(root,'01.01',message='Durable intent',request_id='retry')
                self.assertEqual(raised.exception.details['request_id'],'retry')
                state=Tracker(root).state
                self.assertEqual(len(state.get('notes',[])),int(after))
                note_task(root,'01.01',message='Durable intent',request_id='retry')
                change_state(root,'sync')
                self.assertEqual(len(Tracker(root).state['notes']),1)

    def test_corrupted_note_records_fail_without_mutation_or_tracebacks(self):
        self.setup_tasks(); self.note(request_id='first'); valid=deepcopy(Tracker(self.root).state)
        path=self.root/'task-state.json'
        bad_fields={'operation_id':[], 'task':'99.99', 'message':'Altered', 'digest':'bad',
                    'recorded_at':'2026-02-30T00:00:00+00:00','head':[],'request_id':[],
                    'completion_count':True,'lifecycle_count':999,'complete':'true'}
        for field,value in bad_fields.items():
            with self.subTest(field=field):
                state=deepcopy(valid);state['notes'][0][field]=value;path.write_text(json.dumps(state)+'\n')
                before=self.files();self.cli('check','--json',expected=2);self.assertEqual(before,self.files())
        for notes in ({},[None],[valid['notes'][0],valid['notes'][0]]):
            state=deepcopy(valid);state['notes']=notes;path.write_text(json.dumps(state)+'\n')
            self.cli('status','01.01','--history','--json',expected=2)

    def test_missing_completion_position_is_rejected_by_check_and_history(self):
        self.setup_tasks(); self.note()
        state=Tracker(self.root).state;state['notes'][0]['completion_count']=1
        (self.root/'task-state.json').write_text(json.dumps(state)+'\n')
        for args in (('check',),('status','01.01','--history')):
            self.cli(*args,expected=2)

    def test_note_position_cannot_cross_removal_or_lifecycle_boundaries(self):
        self.setup_tasks(); self.note(); done_task(self.root,'01.01',no_message=True)
        remove_tasks(self.root,['01.01'],allow_done=True);restore_task(self.root,'01.01')
        self.note(message='Second note')
        original=deepcopy(Tracker(self.root).state)
        for position in ((1,1),(0,2),(2,0)):
            state=deepcopy(original)
            state['notes'][1]['completion_count'],state['notes'][1]['lifecycle_count']=position
            (self.root/'task-state.json').write_text(json.dumps(state)+'\n')
            self.cli('check',expected=2)

    def test_invalid_request_keys_and_parser_combinations_have_no_effect(self):
        self.setup_tasks()
        for args in (('note','01.01'),('note','01.01','--no-message'),
                     ('note','01.01','-m','x','--message-file','-'),
                     ('note','01.01','--editor','--dry-run'),
                     ('note','01.01','-m','x','--sequence'),
                     *[('note','01.01','-m','x','--request-id',key) for key in ('','two words','☃','-bad')]):
            before=self.files();self.cli(*args,expected=2);self.assertEqual(before,self.files())

    def test_stdin_read_does_not_hold_writer_lock(self):
        self.setup_tasks()
        process=subprocess.Popen([sys.executable,'-m','queuetie','note','01.01','--message-file','-'],
                 cwd=self.root,env=dict(os.environ,PYTHONPATH=str(ROOT/'src')),stdin=subprocess.PIPE,
                 stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        self.addCleanup(lambda: process.poll() is None and process.kill())
        # Successful independent writer before EOF proves it was not blocked by the pipe.
        self.cli('edit','01.02','--priority','4')
        out,err=process.communicate(b'Acquired before lock\n',timeout=20)
        self.assertEqual(process.returncode,0,out+err)

    def test_simultaneous_distinct_appends_do_not_lose_notes(self):
        self.setup_tasks(); processes=[]
        for index in range(6):
            processes.append(subprocess.Popen([sys.executable,'-m','queuetie','note','01.01','-m',f'Observation {index}'],
                cwd=self.root,env=dict(os.environ,PYTHONPATH=str(ROOT/'src')),stdout=subprocess.PIPE,stderr=subprocess.PIPE))
        for process in processes:
            self.addCleanup(lambda p=process: p.poll() is None and p.kill())
        for process in processes:
            out,err=process.communicate(timeout=30);self.assertEqual(process.returncode,0,out+err)
        notes=Tracker(self.root).state['notes']
        self.assertEqual(len(notes),6)
        self.assertEqual({n['message'].strip() for n in notes},{f'Observation {i}' for i in range(6)})
        self.assertEqual([e['operation_id'] for e in self.history()],[n['operation_id'] for n in notes])

    def test_simultaneous_identical_request_appends_exactly_once(self):
        self.setup_tasks(); processes=[]
        for _ in range(4):
            processes.append(subprocess.Popen([sys.executable,'-m','queuetie','note','01.01','-m','Same intent','--request-id','same'],
                cwd=self.root,env=dict(os.environ,PYTHONPATH=str(ROOT/'src')),stdout=subprocess.PIPE,stderr=subprocess.PIPE))
        for process in processes:
            self.addCleanup(lambda p=process: p.poll() is None and p.kill())
        for process in processes:
            out,err=process.communicate(timeout=30);self.assertEqual(process.returncode,0,out+err)
        self.assertEqual(len(Tracker(self.root).state['notes']),1)

    def test_custom_paths_publish_only_configured_state(self):
        initialize(self.root,paths={'state':'.qt/progress.json','tasks':'plans/Tasks.md','done':'history/Done.md','todo':'plans/Next.md'})
        add_task(self.root,'01.01',title='One');before=self.files();self.note()
        self.assertEqual({p for p in before if before[p]!=self.files()[p]},{'.qt/progress.json'})
        self.assertFalse((self.root/'task-state.json').exists())
        self.cli('check','--generated','--strict-evidence')

    def test_editor_uses_blank_draft_and_shared_conflict_checks(self):
        self.setup_tasks()
        from queuetie.authoring import prepare_editor
        real_run = subprocess.run
        def fake_editor(argv,**kw):
            if argv[0] != 'fake-editor':
                return real_run(argv, **kw)
            path=Path(argv[-1]);self.assertEqual(path.read_text(),'')
            path.write_text('Editor observation\n');return subprocess.CompletedProcess(argv,0)
        with mock.patch.dict(os.environ,{'VISUAL':'fake-editor'}), mock.patch('queuetie.authoring.subprocess.run',side_effect=fake_editor):
            draft=prepare_editor(self.root,'note','01.01')
        self.addCleanup(draft.discard)
        self.note(message='Concurrent note')
        self.note(message=draft.text,expected_revision=draft.revision)
        edit_task(self.root,'01.01',changes={'title':'New target revision'})
        with self.assertRaises(TaskError) as raised:
            self.note(message=draft.text,expected_revision=draft.revision)
        self.assertEqual(raised.exception.code,'conflict')
        self.assertEqual(len(self.history()),2)

    def test_git_provenance_is_captured_and_keyed_replay_keeps_original_head(self):
        self.setup_tasks()
        env={k:v for k,v in os.environ.items() if not k.startswith('GIT_')}
        env.update(GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL=os.devnull)
        def git(*args):
            p=subprocess.run(['git','-c','user.name=Note Test','-c','user.email=note@example.invalid',
                              '-c','commit.gpgsign=false','-c','core.hooksPath=/dev/null',*args],
                              env=env,cwd=self.root,text=True,capture_output=True,timeout=20)
            self.assertEqual(p.returncode,0,p.stderr);return p.stdout.strip()
        git('init','-q','-b','test-main');git('commit','-q','--allow-empty','-m','Initial')
        head=git('rev-parse','HEAD')
        original=self.note(request_id='git-observation')[1]['note']
        self.assertEqual(original['head'],head);self.assertEqual(original['provenance'],'git')
        git('commit','-q','--allow-empty','-m','Independent change')
        self.assertNotEqual(git('rev-parse','HEAD'),head)
        self.assertEqual(self.note(request_id='git-observation')[1]['note'],original)

    def test_pending_completion_cannot_be_recovered_or_changed_by_a_note(self):
        self.setup_tasks();self.note(request_id='preserved')
        def stop(path,text):
            if path.name=='TASKS.md':raise OSError('interrupt before checkbox')
            atomic_write(path,text)
        with mock.patch('queuetie.operations.atomic_write',side_effect=stop):
            with self.assertRaises(OSError):done_task(self.root,'01.01',message='Evidence')
        before=self.files()
        for args in (('note','01.01','-m','New'),('note','01.01','-m','Investigated café input.','--request-id','preserved'),
                     ('note','01.02','-m','Preview','--dry-run')):
            result=self.cli(*args,'--json',expected=2)
            self.assertEqual(json.loads(result.stderr)['error']['code'],'recovery_pending')
            self.assertEqual(before,self.files())
        change_state(self.root,'sync')
        self.assertEqual([r['operation'] for r in self.history()],['note','done'])
        self.cli('check','--generated','--strict-evidence')

    def test_interrupted_reopen_remove_restore_keep_existing_observations(self):
        self.setup_tasks();self.note();done_task(self.root,'01.01',no_message=True)
        original=deepcopy(Tracker(self.root).state['notes'])
        for operation in (lambda:reopen_task(self.root,'01.01',reason='Review'),
                          lambda:remove_tasks(self.root,['01.01']),
                          lambda:restore_task(self.root,'01.01')):
            def stop(path,text):
                if path.name=='TASKS.md':raise OSError('interrupt before catalogue')
                atomic_write(path,text)
            with mock.patch('queuetie.operations.atomic_write',side_effect=stop):
                with self.assertRaises(OSError):operation()
            before=self.files();self.cli('note','01.02','-m','No bypass',expected=2)
            self.assertEqual(before,self.files());change_state(self.root,'sync')
            self.assertEqual(Tracker(self.root).state['notes'],original)
        self.assertEqual([r['operation'] for r in self.history()],['note','done','reopen','remove','restore'])

    def test_editor_revision_rejects_same_checkbox_after_completion_reopening_cycle(self):
        self.setup_tasks()
        from queuetie.authoring import prepare_editor
        real_run = subprocess.run
        def fake_editor(argv,**kw):
            if argv[0] != 'fake-editor':
                return real_run(argv, **kw)
            Path(argv[-1]).write_text('Observation');return subprocess.CompletedProcess(argv,0)
        with mock.patch.dict(os.environ,{'VISUAL':'fake-editor'}),mock.patch('queuetie.authoring.subprocess.run',side_effect=fake_editor):
            draft=prepare_editor(self.root,'note','01.01')
        self.addCleanup(draft.discard)
        done_task(self.root,'01.01',message='Completed during editing')
        reopen_task(self.root,'01.01',reason='Reopened during editing')
        before=self.files()
        with self.assertRaises(TaskError):self.note(message=draft.text,expected_revision=draft.revision)
        self.assertEqual(before,self.files())

    def test_external_catalogue_change_during_preparation_is_not_overwritten(self):
        self.setup_tasks();path=self.root/'TASKS.md'
        import uuid
        original_uuid=uuid.uuid4
        def changed():
            path.write_bytes(path.read_bytes().replace(b'First acceptance',b'Changed acceptance'))
            return original_uuid()
        with mock.patch('queuetie.notes.uuid.uuid4',side_effect=changed):
            with self.assertRaises(TaskError) as raised:self.note()
        self.assertEqual(raised.exception.code,'conflict')
        self.assertIn(b'Changed acceptance',path.read_bytes())
        self.assertEqual(Tracker(self.root).state.get('notes',[]),[])

    def test_old_archive_upgrade_preserves_its_unknown_operation_identity(self):
        self.setup_tasks();remove_tasks(self.root,['01.01'])
        path=self.root/'task-state.json';state=Tracker(self.root).state
        state=as_schema(state,3);path.write_text(json.dumps(state)+'\n')
        original=deepcopy(state['removed']);self.note(ident='01.02')
        state=Tracker(self.root).state
        self.assertEqual(state['removed'],original)
        self.assertEqual(state['lifecycle'][0]['operation_id'],None)
        self.assertEqual(self.history('01.01')[0]['source'],'archive')
        self.assertEqual(self.history('01.02')[0]['operation'],'note')

    def test_corrupt_or_missing_journal_blocks_new_note_without_repair(self):
        self.setup_tasks()
        for raw in (None,b'\xff',b'<!-- task-completion: malformed -->'):
            path=self.root/'DONE.md'
            if raw is None:path.unlink(missing_ok=True)
            else:path.write_bytes(raw)
            before=self.files();self.cli('note','01.01','-m','Not a journal repair',expected=2)
            self.assertEqual(before,self.files())
