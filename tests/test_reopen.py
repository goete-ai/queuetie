"""Explicit reopening preserves evidence and never cascades without named consent."""
from copy import deepcopy
import json
from queuetie.journal import read_journal
from queuetie.lifecycle import reopen_task
from queuetie.operations import initialize, add_task, done_task, change_state, edit_task
from queuetie.removal import remove_tasks
from queuetie.sequence_ops import change_sequence
from queuetie.tracker import Tracker
from queuetie.errors import TaskError
from test_product import ProductCase


class ReopenTests(ProductCase):
    def done(self):
        self.setup_tasks()
        done_task(self.root, '01.01', message='Test passed.')

    def test_reopen_preserves_description_journal_and_history_and_retry_bytes(self):
        self.done()
        before = Tracker(self.root)
        journal = (self.root/'DONE.md').read_bytes()
        result, event = reopen_task(self.root, '01.01', reason='Fix a regression')
        self.assertFalse(result.tasks['01.01'].done)
        self.assertEqual(result.tasks['01.01'].description, before.tasks['01.01'].description)
        self.assertEqual(result.state['completions'], before.state['completions'])
        self.assertEqual((self.root/'DONE.md').read_bytes(), journal)
        self.assertIsNone(result.active())
        self.assertFalse(event['recovered'])
        snapshot = self.files()
        retried, receipt = reopen_task(self.root, '01.01', reason='Fix a regression')
        self.assertEqual(snapshot, self.files())
        self.assertTrue(receipt['already_applied'])
        self.assertEqual(receipt['operation_id'], event['operation_id'])
        self.cli('check', '--generated', '--strict-evidence')

    def test_identical_completion_messages_across_real_cycles_have_distinct_ids(self):
        self.done()
        for _ in range(2):
            self.cli('reopen', '01.01', '--reason', 'Review again')
            self.cli('reopen', '01.01', '--reason', 'Review again')
            self.cli('done', '01.01', '-m', 'Test passed.')
            self.cli('done', '01.01', '-m', 'Test passed.')
        records = read_journal(self.root/'DONE.md').records
        self.assertEqual(len(records), 3)
        self.assertEqual(len({r.cycle for r in records}), 3)
        self.assertEqual(len(Tracker(self.root).state['lifecycle']), 2)
        self.assertGreaterEqual(Tracker(self.root).state['schema'], 5)  # 11 with scope history (38.02)
        self.cli('check', '--strict-evidence', '--generated')

    def test_omitted_messages_still_distinguish_cycles(self):
        self.setup_tasks()
        for n in range(2):
            done_task(self.root, '01.01', no_message=True)
            if n == 0:
                reopen_task(self.root, '01.01', reason='Needs another pass')
        self.assertEqual(len(read_journal(self.root/'DONE.md').records), 2)
        self.cli('done', '01.02', expected=2)

    def test_exact_affected_set_includes_sequence_suffix_and_completed_gate(self):
        self.setup_tasks()
        change_sequence(self.root, 'add', 'order', title='Order', items=['01.01', '01.02'])
        add_task(self.root, 'G01.1', title='Accept all')
        for ident in ('01.01', '01.02', 'G01.1'):
            done_task(self.root, ident, message='Accepted')
        before = self.files()
        failure = self.cli('reopen', '01.01', '--reason', 'Correction', expected=2)
        self.assertIn('01.02', failure.stderr); self.assertIn('G01.1', failure.stderr)
        self.assertEqual(before, self.files())
        preview = json.loads(self.cli('reopen', '01.01', '--reason', 'Correction', '--dry-run', '--json').stdout)['data']
        self.assertFalse(preview['can_apply'])
        self.assertEqual(preview['missing_decisions'], ['01.02', 'G01.1'])
        self.assertEqual(before, self.files())
        self.cli('reopen', '01.01', '--reason', 'Correction', '--also', 'G01.1', '01.02')
        self.assertEqual(Tracker(self.root).done, set())
        self.assertEqual((self.root/'DONE.md').read_bytes(), before['DONE.md'][0])
        self.cli('check', '--strict-evidence', '--generated')

    def test_reason_unknown_pending_removed_and_extra_decisions_are_no_op_errors(self):
        self.done()
        remove_tasks(self.root, ['01.02'])
        before = self.files()
        for args in [('reopen', '01.01'), ('reopen', '01.01', '--reason', ' '),
                     ('reopen', '99.99', '--reason', 'Unknown'), ('reopen', '01.02', '--reason', 'Removed'),
                     ('reopen', '01.01', '--reason', 'Bad', '--also', '01.02'),
                     ('reopen', '01.01', '--reason', 'Bad', '--also', '01.01', '01.01')]:
            self.cli(*args, expected=2)
            self.assertEqual(before, self.files())
        reopen_task(self.root, '01.01', reason='Valid')
        before = self.files()
        self.cli('reopen', '01.01', '--reason', 'Different request', expected=2)
        self.assertEqual(before, self.files())

    def test_optional_root_requires_opt_in_but_named_completed_optional_dependant_is_explicit(self):
        initialize(self.root, optional_groups=['90'])
        add_task(self.root, '01.01', title='Required')
        add_task(self.root, '90.01', title='Optional', requires=['01.01'])
        done_task(self.root, '01.01', message='Accepted')
        done_task(self.root, '90.01', message='Accepted', include_optional=True)
        self.cli('reopen', '90.01', '--reason', 'Review', expected=2)
        self.cli('reopen', '01.01', '--reason', 'Review', '--also', '90.01')
        self.assertEqual(Tracker(self.root).done, set())
        done_task(self.root, '01.01', message='Accepted')
        done_task(self.root, '90.01', message='Accepted', include_optional=True)
        self.cli('reopen', '90.01', '--reason', 'Review', '--include-optional')

    def test_active_independent_work_survives_and_is_never_reselected(self):
        self.done()
        change_state(self.root, 'select', ident='01.02')
        state = deepcopy(Tracker(self.root).state)
        reopen_task(self.root, '01.01', reason='Review')
        updated = Tracker(self.root)
        self.assertEqual(updated.state['current'], state['current'])
        self.assertEqual(updated.state['selections'], state['selections'])

    def test_imported_checkbox_with_handwritten_history_gains_no_fabricated_evidence(self):
        self.setup_tasks()
        path = self.root/'TASKS.md'
        path.write_bytes(path.read_bytes().replace(b'- [ ] **01.01', b'- [x] **01.01'))
        journal = self.root/'DONE.md'; journal.write_text('# Completed\n\nOld human notes.\n')
        saved = journal.read_bytes()
        self.cli('reopen', '01.01', '--reason', 'Review inherited claim')
        self.assertEqual(journal.read_bytes(), saved)
        self.assertEqual(Tracker(self.root).state['completions'], {})
        self.cli('done', '01.01', '-m', 'Actual new evidence')
        self.assertEqual(len(read_journal(journal).records), 1)
        self.assertTrue(journal.read_bytes().startswith(saved))

    def test_valid_preview_has_no_event_and_does_not_create_missing_lock(self):
        self.done()
        (self.root/'.task-state.lock').unlink()
        before = self.files()
        data = json.loads(self.cli('reopen', '01.01', '--reason', 'Preview', '--dry-run', '--json').stdout)['data']
        self.assertTrue(data['can_apply']); self.assertIsNone(data['operation_id'])
        self.assertFalse((self.root/'.task-state.lock').exists())
        self.assertEqual(before, self.files())

    def test_reopen_changes_only_checkbox_bytes_even_with_crlf_unicode(self):
        self.done()
        path = self.root/'TASKS.md'; path.write_bytes(path.read_bytes().replace(b'\n', b'\r\n'))
        before = path.read_bytes()
        reopen_task(self.root, '01.01', reason='Café correction')
        self.assertEqual(path.read_bytes(), before.replace(b'- [x] **01.01', b'- [ ] **01.01'))
        self.assertEqual(Tracker(self.root).state['lifecycle'][-1]['reason'], 'Café correction')

    def test_manual_recheck_after_explicit_reopen_cannot_reuse_old_evidence(self):
        self.done(); reopen_task(self.root, '01.01', reason='Incomplete')
        path = self.root/'TASKS.md'; path.write_bytes(path.read_bytes().replace(b'- [ ] **01.01', b'- [x] **01.01'))
        self.cli('sync')
        self.assertIn('01.01', self.cli('check', '--strict-evidence', expected=2).stderr)
        before = self.files()
        self.cli('done', '01.01', '-m', 'Test passed.', expected=2)
        self.assertEqual(before, self.files())

    def test_python_iterable_decisions_and_invalid_types_match_cli_policy(self):
        self.setup_tasks();edit_task(self.root,'01.02',changes={'requires':['01.01']})
        for ident in ('01.01','01.02'):done_task(self.root,ident,message='Accepted')
        for invalid in (None, '01.02', [None], ['01.02', '01.02']):
            with self.assertRaises(TaskError):reopen_task(self.root,'01.01',reason='Fix',also=invalid)
        reopen_task(self.root,'01.01',reason='Fix',also=(i for i in ['01.02']))
        self.assertEqual(Tracker(self.root).done,set())

    def test_concurrent_identical_reopen_requests_publish_one_event(self):
        import os
        import subprocess
        import sys
        from test_product import ROOT
        self.done()
        env=dict(os.environ,PYTHONPATH=str(ROOT/'src'))
        processes=[subprocess.Popen([sys.executable,'-m','queuetie','--root',str(self.root),
                   'reopen','01.01','--reason','Same correction'],env=env,text=True,
                   stdout=subprocess.PIPE,stderr=subprocess.PIPE) for _ in range(3)]
        def cleanup():
            for process in processes:
                if process.poll() is None:process.kill()
                process.communicate(timeout=5)
        self.addCleanup(cleanup)
        for process in processes:
            out,err=process.communicate(timeout=45);self.assertEqual(process.returncode,0,out+err)
        tracker=Tracker(self.root)
        self.assertEqual(len(tracker.state['lifecycle']),1)
        self.assertFalse(tracker.tasks['01.01'].done)
        self.cli('check','--generated','--strict-evidence')
