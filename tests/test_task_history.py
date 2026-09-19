"""Completion and correction history is read-only and explicit about unknown facts."""
from copy import deepcopy
import hashlib
import json
from queuetie.errors import TaskError
from queuetie.lifecycle import reopen_task,restore_task
from queuetie.operations import initialize,add_task,done_task,edit_task
from queuetie.removal import remove_tasks
from queuetie.tracker import Tracker
from test_product import ProductCase


class TaskHistoryTests(ProductCase):
    def test_identical_messages_are_ordered_with_reopen_remove_restore_events(self):
        self.setup_tasks();done_task(self.root,'01.01',message='Repeated evidence')
        reopen_task(self.root,'01.01',reason='Regression');done_task(self.root,'01.01',message='Repeated evidence')
        remove_tasks(self.root,['01.01'],allow_done=True);restore_task(self.root,'01.01',reason='Mistaken retirement')
        before=self.files();result=Tracker(self.root).status('01.01',history=True)
        self.assertEqual([e['operation'] for e in result['history']],['done','reopen','done','remove','restore'])
        self.assertEqual(result['status'],'done');self.assertTrue(result['complete'])
        self.assertEqual(result['history'][1]['reason'],'Regression')
        self.assertNotEqual(result['history'][0]['cycle'],result['history'][2]['cycle'])
        self.assertEqual(result,json.loads(self.cli('status','01.01','--history','--json').stdout)['data'])
        human=self.cli('status','01.01','--history').stdout
        for phrase in ('Regression','Mistaken retirement','Repeated evidence','current status: done'):
            self.assertIn(phrase,human)
        self.assertEqual(before,self.files())

    def test_no_message_marker_is_explicit_and_old_completions_do_not_set_current_status(self):
        self.setup_tasks();done_task(self.root,'01.01',no_message=True)
        reopen_task(self.root,'01.01',reason='Not finished')
        result=Tracker(self.root).status('01.01',history=True)
        self.assertFalse(result['complete']);self.assertEqual(result['status'],'ready')
        self.assertTrue(result['history'][0]['message_omitted'])
        self.assertIn('--no-message',self.cli('status','01.01','--history').stdout)

    def test_digest_only_history_preserves_unknown_provenance_and_raw_handwritten_context(self):
        self.setup_tasks()
        payload='Old managed evidence.\n';digest=hashlib.sha256(payload.encode()).hexdigest()
        text=('# Completed\n\n<a id="todo-01-01"></a>\n## 01.01 — Old title\n\n'
              'Handwritten café history.\n\n<!-- task-completion: 01.01 '+digest+' -->\n'+payload+
              '<!-- /task-completion: 01.01 '+digest+' -->\n\nHandwritten ending.\n')
        (self.root/'DONE.md').write_text(text)
        result=Tracker(self.root).status('01.01',history=True)
        record=result['history'][0]
        self.assertIsNone(record['recorded_at']);self.assertIsNone(record['head']);self.assertIsNone(record['operation_id'])
        self.assertEqual(record['provenance'],'unknown')
        self.assertIn('Handwritten café history.',result['journal_context'])
        self.assertIn('Handwritten ending.',result['journal_context'])
        self.assertNotIn(payload,result['journal_context'])
        self.assertIn('time unknown',self.cli('status','01.01','--history').stdout)
        self.assertEqual((self.root/'DONE.md').read_text(),text)

    def test_current_removed_archive_without_lifecycle_schema_is_inspectable(self):
        self.setup_tasks();remove_tasks(self.root,['01.01'])
        path=self.root/'task-state.json'; state=json.loads(path.read_text())
        for key in ('lifecycle','pending_lifecycle','completions','pending_completion'):state.pop(key)
        state['schema']=3;path.write_text(json.dumps(state))
        before=self.files();result=Tracker(self.root).status('01.01',history=True)
        self.assertEqual(result['status'],'removed');self.assertEqual(result['history'][0]['operation'],'remove')
        self.assertIsNone(result['history'][0]['operation_id'])
        self.assertIn('First acceptance criteria.',result['history'][0]['archived_definition'])
        self.assertEqual(Tracker(self.root).state['schema'],3)
        self.cli('status','01.01','--history');self.assertEqual(before,self.files())

    def test_repeated_retirements_show_all_definitions_and_separate_restoration_events(self):
        self.setup_tasks()
        for description in ('First retired definition','Second retired definition'):
            edit_task(self.root,'01.01',changes={'description':description})
            remove_tasks(self.root,['01.01']);restore_task(self.root,'01.01')
        remove_tasks(self.root,['01.01'])
        result=Tracker(self.root).status('01.01',history=True)
        self.assertEqual([r['operation'] for r in result['history']],['remove','restore','remove','restore','remove'])
        self.assertIn('First retired definition',result['history'][0]['archived_definition'])
        self.assertIn('Second retired definition',result['history'][2]['archived_definition'])

    def test_affected_task_history_names_the_original_requested_task(self):
        self.setup_tasks();edit_task(self.root,'01.02',changes={'requires':['01.01']})
        for i in ('01.01','01.02'):done_task(self.root,i,message='Accepted')
        reopen_task(self.root,'01.01',reason='Review chain',also=['01.02'])
        result=Tracker(self.root).status('01.02',history=True)
        self.assertEqual(result['history'][-1]['requested_task'],'01.01')
        self.assertIn('Explicit affected-item decision for: 01.01',self.cli('status','01.02','--history').stdout)

    def test_empty_history_does_not_create_a_missing_lock_or_touch_mtimes(self):
        self.setup_tasks();(self.root/'.task-state.lock').unlink();before=self.files()
        result=json.loads(self.cli('status','01.01','--history','--json').stdout)['data']
        self.assertEqual(result['history'],[]);self.assertEqual(result['journal_context'],'')
        self.assertFalse((self.root/'.task-state.lock').exists());self.assertEqual(before,self.files())

    def test_history_read_rejects_damaged_or_missing_managed_journal(self):
        self.setup_tasks();done_task(self.root,'01.01',message='Verified')
        path=self.root/'DONE.md';original=path.read_bytes()
        for raw in (b'\xff',original.replace(b'Verified',b'Altered')):
            path.write_bytes(raw);before=self.files();self.cli('status','01.01','--history',expected=2)
            self.assertEqual(before,self.files())
        path.unlink();self.cli('status','01.01','--history',expected=2)

    def test_malformed_lifecycle_records_are_errors_not_tracebacks(self):
        self.setup_tasks();done_task(self.root,'01.01',message='Verified');reopen_task(self.root,'01.01',reason='Review')
        path=self.root/'task-state.json';original=json.loads(path.read_text())
        for field,value in [('tasks',[None]),('operation_id',[]),('operation','invalid'),('reason',None),
                            ('recorded_at','2026-02-30T01:00:00+00:00'),('completion_counts',{'01.01':999}),
                            ('archives',[]),('head','bad'),('source',[]),('task',{})]:
            altered=deepcopy(original);altered['lifecycle'][0][field]=value
            path.write_text(json.dumps(altered));before=self.files()
            self.cli('status','01.01','--history',expected=2);self.assertEqual(before,self.files())
        path.write_text(json.dumps(original));self.cli('status','01.01','--history')

    def test_history_mode_rejects_ambiguous_selectors_and_preserves_ordinary_status_shape(self):
        self.setup_tasks();before=self.files()
        for args in [('status','--history'),('status','--sequence','x','--history'),
                     ('status','01.01','--context','--history'),('status','01.01','--impact','--history'),
                     ('status','99.99','--history')]:
            self.cli(*args,expected=2);self.assertEqual(before,self.files())
        self.assertNotIn('history',json.loads(self.cli('status','01.01','--json').stdout)['data'])
        with self.assertRaises(TaskError):Tracker(self.root).status('01.01',context=True,history=True)
