"""Completion identity is independent of payload; retries remain idempotent."""
from copy import deepcopy
from dataclasses import replace
import json
import os
import subprocess
import sys
from unittest import mock
from queuetie.errors import TaskError
from queuetie.journal import read_journal, parse_journal
from queuetie.operations import done_task, change_state
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker
from test_product import ProductCase, ROOT
from test_journal import record


class CompletionCycleTests(ProductCase):
    def manual_reopen(self):
        # Explicit fixture until the public reopen consumer is implemented.
        path=self.root/'TASKS.md'
        path.write_bytes(path.read_bytes().replace(b'- [x] **01.01',b'- [ ] **01.01'))
        change_state(self.root,'sync')

    def test_same_message_new_cycle_and_successful_retry(self):
        self.setup_tasks()
        done_task(self.root,'01.01',message='Same result.')
        once=(self.root/'DONE.md').read_bytes();state=Tracker(self.root).state
        self.assertGreaterEqual(state['schema'],4)  # 11 since 38.02: the first add starts scope history
        before=self.files();done_task(self.root,'01.01',message='Same result.')
        self.assertEqual(before,self.files())
        self.manual_reopen()
        done_task(self.root,'01.01',message='Same result.')
        journal=read_journal(self.root/'DONE.md')
        self.assertEqual(len(journal.records),2)
        self.assertEqual(len({r.cycle for r in journal.records}),2)
        self.assertEqual(len({r.digest for r in journal.records}),1)
        self.assertTrue(journal.text.encode().startswith(once))
        self.cli('check','--generated','--strict-evidence')
        before=self.files();done_task(self.root,'01.01',message='Same result.')
        self.assertEqual(before,self.files())

    def test_explicit_no_message_recompletion_creates_second_event(self):
        self.setup_tasks();done_task(self.root,'01.01',no_message=True)
        self.manual_reopen();done_task(self.root,'01.01',no_message=True)
        records=read_journal(self.root/'DONE.md').records
        self.assertEqual(len(records),2);self.assertNotEqual(records[0].cycle,records[1].cycle)
        self.assertEqual(records[0].payload,records[1].payload)
        self.cli('check','--strict-evidence')

    def test_different_message_on_completed_task_rejected_without_writes(self):
        self.setup_tasks();done_task(self.root,'01.01',message='First result.')
        before=self.files()
        with self.assertRaisesRegex(TaskError,'already complete'):
            done_task(self.root,'01.01',message='Different result.')
        self.assertEqual(before,self.files())

    def test_deleting_entire_managed_record_is_detectable(self):
        self.setup_tasks();done_task(self.root,'01.01',message='Retain this result.')
        path=self.root/'DONE.md';path.write_text('# Completed work\n')
        before=self.files()
        self.assertIn('missing records',self.cli('check',expected=2).stderr)
        with self.assertRaises(TaskError):done_task(self.root,'01.01',message='Retain this result.')
        self.assertEqual(before,self.files())

    def test_provenance_tampering_is_detected_against_ledger(self):
        self.setup_tasks();done_task(self.root,'01.01',message='Verified.')
        path=self.root/'DONE.md';raw=path.read_text()
        stamp=read_journal(path).records[0].recorded_at
        path.write_text(raw.replace(stamp,'2000-01-01T00:00:00+00:00'))
        self.assertIn('metadata differs',self.cli('check',expected=2).stderr)

    def test_concurrent_same_message_has_one_cycle(self):
        self.setup_tasks()
        env=dict(os.environ,PYTHONPATH=str(ROOT/'src'))
        argv=[sys.executable,'-m','queuetie','--root',str(self.root),'done','01.01','-m','Concurrent result.']
        children=[subprocess.Popen(argv,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) for _ in range(3)]
        for child in children:
            out,err=child.communicate(timeout=30)
            self.assertEqual(child.returncode,0,out+err)
        self.assertEqual(len(read_journal(self.root/'DONE.md').records),1)
        self.assertEqual(len(Tracker(self.root).state['completions']['01.01']),1)

    def test_legacy_records_retained_but_pending_completion_gets_new_identity(self):
        self.setup_tasks();path=self.root/'DONE.md';old=record(payload='Same result.\n');path.write_text(old)
        done_task(self.root,'01.01',message='Same result.')
        records=read_journal(path).records
        self.assertIsNone(records[0].cycle);self.assertIsNotNone(records[1].cycle)
        self.assertEqual(records[0].digest,records[1].digest)
        self.assertTrue(path.read_text().startswith(old))
        self.cli('check','--strict-evidence')

    def test_deleted_state_entry_does_not_silently_reclassify_cycle_as_handwritten(self):
        self.setup_tasks();done_task(self.root,'01.01',message='Result.')
        path=self.root/'task-state.json';state=json.loads(path.read_text());state['completions']={}
        path.write_text(json.dumps(state))
        # Refused, never reclassified: since 38.02 the scope history's reference
        # to the deleted cycle is the first inconsistency found.
        self.assertRegex(self.cli('check',expected=2).stderr,'untracked records|references a missing ledger record')

    def test_duplicate_cycle_across_tasks_is_rejected(self):
        self.setup_tasks();done_task(self.root,'01.01',message='Result.')
        done_task(self.root,'01.02',message='Result.')
        path=self.root/'DONE.md';journal=read_journal(path)
        text=journal.text.replace(journal.records[1].cycle,journal.records[0].cycle)
        with self.assertRaisesRegex(TaskError,'duplicate managed'):
            parse_journal(text)

    def test_invalid_cycle_state_rejected_before_any_publication(self):
        self.setup_tasks();done_task(self.root,'01.01',message='Result.')
        path=self.root/'task-state.json';valid=json.loads(path.read_text())
        for field,value in [('cycle','not-a-cycle'),('digest','no-digest'),('head','HEAD'),
                            ('recorded_at','2026-02-30T00:00:00+00:00')]:
            state=deepcopy(valid);state['completions']['01.01'][0][field]=value;path.write_text(json.dumps(state))
            before=self.files()
            with self.subTest(field=field),self.assertRaises(TaskError):
                done_task(self.root,'01.02',message='Must not be saved.')
            self.assertEqual(before,self.files())

    def test_interrupted_exact_retry_uses_same_identity(self):
        self.setup_tasks()
        def writer(path,text):
            if path.name=='TASKS.md':raise OSError('injected interruption')
            atomic_write(path,text)
        with mock.patch('queuetie.operations.atomic_write',side_effect=writer):
            with self.assertRaises(OSError):done_task(self.root,'01.01',message='Retry this cycle.')
        first=read_journal(self.root/'DONE.md').records[0]
        done_task(self.root,'01.01',message='Retry this cycle.')
        records=read_journal(self.root/'DONE.md').records
        self.assertEqual(len(records),1);self.assertEqual(records[0].cycle,first.cycle)
        self.cli('check','--generated','--strict-evidence')

    def test_init_cannot_recreate_a_journal_whose_cycles_are_tracked(self):
        self.setup_tasks();done_task(self.root,'01.01',message='Preserve evidence.')
        (self.root/'DONE.md').unlink();before=self.files()
        self.assertIn('completion journal is missing',self.cli('init',expected=2).stderr)
        self.assertEqual(before,self.files())


class JournalWhitespaceTests(ProductCase):
    """New records add no trailing blank line for `git diff --check` to flag (35.06)."""
    def git(self,*args,expected=0):
        env=dict(os.environ,GIT_AUTHOR_NAME='Test',GIT_AUTHOR_EMAIL='test@example.com',
                 GIT_COMMITTER_NAME='Test',GIT_COMMITTER_EMAIL='test@example.com')
        result=subprocess.run(['git',*args],cwd=self.root,env=env,text=True,capture_output=True,timeout=30)
        self.assertEqual(result.returncode,expected,result.stdout+result.stderr)
        return result

    def committed(self):
        self.git('add','-A');self.git('commit','-qm','step')

    def assert_clean(self):
        self.git('diff','--check')
        self.assertFalse((self.root/'DONE.md').read_text().endswith('\n\n'))

    def test_completions_retries_and_sync_add_no_trailing_blank_line(self):
        self.git('init','-q');self.cli('init','--done-file','DONE.md')
        self.cli('add','--title','First');self.cli('add','--title','Second');self.committed()
        self.cli('done','01.01','--message','Direct validation passed.');self.assert_clean()
        before=self.files();self.cli('done','01.01','--message','Direct validation passed.')
        self.assertEqual(before,self.files())  # exact retry
        self.cli('sync');self.assert_clean();self.committed()
        (self.root.parent/f'{self.root.name}-message').write_text('Line one.\n\nLine two.\n')
        self.addCleanup((self.root.parent/f'{self.root.name}-message').unlink)
        self.cli('done','01.02','--message-file',str(self.root.parent/f'{self.root.name}-message'))
        self.assert_clean();self.cli('sync');self.assert_clean();self.committed()
        # A new cycle in an earlier section keeps the blank line before the next section.
        self.cli('reopen','01.01','--reason','Recheck.');self.committed()
        self.cli('done','01.01','--message','Rechecked.');self.assert_clean()
        text=(self.root/'DONE.md').read_text()
        self.assertIn('-->\n\n<a id="todo-01-02"></a>',text)
        self.assertEqual(len(read_journal(self.root/'DONE.md').records),3)
        self.cli('check','--generated','--strict-evidence')

    def test_journal_ending_in_a_blank_line_keeps_its_bytes(self):
        self.setup_tasks();path=self.root/'DONE.md'
        path.write_text(path.read_text()+'Handwritten history.\n\n')
        before=path.read_bytes()
        done_task(self.root,'01.01',message='Appended.')
        after=path.read_bytes()
        self.assertTrue(after.startswith(before));self.assertFalse(after.endswith(b'\n\n'))
        self.cli('check','--strict-evidence')
