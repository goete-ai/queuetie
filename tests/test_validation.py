"""Project-level evidence checking reports damage without inventing history."""
import hashlib
import json
from queuetie.operations import done_task, initialize, add_task, change_state
from queuetie.removal import remove_tasks
from queuetie.validation import check_project
from queuetie.tracker import Tracker
from queuetie.errors import TaskError
from test_product import ProductCase


class ValidationTests(ProductCase):
    def test_missing_journal_rejected_even_without_generated_check(self):
        self.setup_tasks();(self.root/'DONE.md').unlink()
        before=self.files()
        for args in [('check',),('check','--generated')]:
            result=self.cli(*args,expected=2)
            self.assertIn('completion journal is missing',result.stderr)
            self.assertEqual(before,self.files())

    def test_corrupt_payload_and_invalid_utf8_rejected_without_writes(self):
        self.setup_tasks();done_task(self.root,'01.01',message='Actual verification.')
        path=self.root/'DONE.md';valid=path.read_bytes()
        for raw,match in [(valid.replace(b'Actual verification.',b'False claim.'),'altered'),
                          (b'\xff','UTF-8')]:
            path.write_bytes(raw);before=self.files()
            for args in [('check',),('check','--generated')]:
                self.assertIn(match,self.cli(*args,expected=2).stderr)
                self.assertEqual(before,self.files())

    def test_manual_completion_warns_and_strict_check_rejects(self):
        self.setup_tasks();p=self.root/'TASKS.md';p.write_bytes(p.read_bytes().replace(b'- [ ] **01.01',b'- [x] **01.01'))
        change_state(self.root,'sync');before=self.files()
        result=json.loads(self.cli('check','--generated','--json').stdout)['data']
        self.assertEqual(result['warnings'][0]['task'],'01.01')
        self.assertEqual(result['warnings'][0]['code'],'unmanaged-completion')
        self.assertIn('01.01',self.cli('check','--strict-evidence',expected=2).stderr)
        self.assertEqual(before,self.files())

    def test_valid_completed_and_removed_records_pass(self):
        self.setup_tasks();done_task(self.root,'01.01',message='Verified.')
        self.cli('check','--generated','--strict-evidence')
        remove_tasks(self.root,['01.01'],allow_done=True)
        before=self.files();self.cli('check','--generated','--strict-evidence')
        self.assertEqual(before,self.files())

    def test_unknown_managed_identity_fails_but_handwritten_history_is_retained(self):
        self.setup_tasks();done_task(self.root,'01.01',message='Verified.')
        p=self.root/'DONE.md';original=p.read_text();p.write_text(original.replace('01.01','99.99').replace('todo-01-01','todo-99-99'))
        before=self.files();self.assertIn('unknown task 99.99',self.cli('check',expected=2).stderr)
        self.assertEqual(before,self.files())
        p.write_text(original+'\n## 99.99 — Imported notes\n\nOld handwritten evidence.\n')
        self.cli('check')

    def test_old_evidence_on_pending_task_does_not_complete_it(self):
        self.setup_tasks();done_task(self.root,'01.01',message='Historical event.')
        p=self.root/'TASKS.md';p.write_bytes(p.read_bytes().replace(b'- [x] **01.01',b'- [ ] **01.01'))
        change_state(self.root,'sync');before=self.files()
        self.cli('check','--generated','--strict-evidence')
        self.assertFalse(Tracker(self.root).tasks['01.01'].done)
        self.assertEqual(before,self.files())

    def test_custom_nested_paths_and_no_git(self):
        initialize(self.root,paths={'tasks':'planning/WORK.md','todo':'planning/NEXT.md','done':'history/FINISHED.md'})
        add_task(self.root,'01.01',title='Nested');done_task(self.root,'01.01',no_message=True)
        result=json.loads(self.cli('check','--generated','--strict-evidence','--json').stdout)['data']
        self.assertEqual(result['journal']['file'],'history/FINISHED.md')
        self.assertEqual(result['journal']['managed_records'],1)
        self.assertEqual(result['warnings'],[])
        self.assertIsNone(result['head'])

    def test_generated_view_is_separate_from_journal_check(self):
        self.setup_tasks();(self.root/'TODO.md').write_text('Stale view\n');before=self.files()
        self.cli('check');self.assertIn('stale',self.cli('check','--generated',expected=2).stderr)
        self.assertEqual(before,self.files())
