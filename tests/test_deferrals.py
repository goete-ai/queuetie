"""Waiting modes through ordinary commands, retained history, and publication faults."""
from __future__ import annotations
from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from queuetie.deferrals import mode, validate_record
from queuetie.errors import TaskError
from queuetie.lifecycle import reopen_task, restore_task
from queuetie.operations import add_task, change_state, done_task, edit_task, initialize
from queuetie.removal import remove_tasks
from queuetie.sequence_ops import change_sequence
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker
from disposition_storage_support import legacy_state
from test_product import ProductCase, ROOT


class WaitingCase(ProductCase):
    def git(self, *args):
        env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
        env.update(GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull)
        result = subprocess.run(['git', '-c', 'user.name=Queuetie Test',
                                 '-c', 'user.email=test@example.invalid', '-c', 'commit.gpgsign=false',
                                 '-c', 'core.hooksPath=/dev/null', *args], cwd=self.root,
                                env=env, text=True, capture_output=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout.strip()

    def commit(self, message='Independent work', **kwargs):
        self.git('commit', '-q', '--allow-empty', '-m', message, *(['--amend'] if kwargs.get('amend') else []))
        return self.git('rev-parse', 'HEAD')

    def with_git(self):
        self.git('init', '-q', '-b', 'test-main')
        return self.commit('Initial history')

    def defer(self, ident='01.01', reason='Wait for external review', **kwargs):
        return change_state(self.root, 'defer', ident=ident, reason=reason, **kwargs)

    def history(self, ident='01.01'):
        return Tracker(self.root).status(ident, history=True)


class IndefiniteTests(WaitingCase):
    def test_no_git_default_is_indefinite_and_persists_mode_without_fake_count(self):
        self.setup_tasks()
        legacy_state(self.root)  # a project from before scope history (38.02)
        self.cli('defer', '01.01', '--reason', '  Waiting for café review.  ')
        tracker = Tracker(self.root)
        self.assertEqual(tracker.state['schema'], 6)
        entry = tracker.state['deferrals']['01.01']
        self.assertEqual(entry, dict(mode='indefinite', reason='Waiting for café review.', at_commit=None, history=[]))
        row = tracker.deferral('01.01')
        self.assertEqual(row['state'], 'deferred')
        self.assertEqual(row['mode'], 'indefinite')
        for key in ('for_commits', 'elapsed_commits', 'remaining_commits'):
            self.assertIsNone(row[key])
        self.assertEqual(tracker.status('01.01')['status'], 'deferred')
        self.assertFalse((self.root / '.git').exists())
        self.cli('check', '--generated', '--strict-evidence')

    def test_explicit_indefinite_and_exact_retry_preserve_bytes_and_mtimes(self):
        self.setup_tasks()
        self.cli('defer', '01.01', '--indefinite', '--reason', 'Waiting')
        before = self.files()
        self.cli('defer', '01.01', '--reason', 'Waiting')
        self.assertEqual(before, self.files())
        self.assertEqual(len(self.history()['deferral_history']), 1)

    def test_unborn_repository_uses_same_default_and_rejects_commit_lifetime(self):
        self.git('init', '-q', '-b', 'test-main')
        self.setup_tasks()
        self.defer()
        self.assertIsNone(Tracker(self.root).deferral('01.01')['at_commit'])
        before = self.files()
        self.cli('defer', '01.02', '--for-commits', '5', '--reason', 'Wait for commits', expected=2)
        self.assertEqual(before, self.files())

    def test_commit_lifetime_in_plain_directory_fails_without_any_publication(self):
        self.setup_tasks()
        before = self.files()
        self.cli('defer', '01.01', '--for-commits', '3', '--reason', 'Wait', expected=2)
        self.assertEqual(before, self.files())

    def test_no_git_executable_is_needed_for_indefinite_wait(self):
        self.setup_tasks()
        env = dict(os.environ, PATH=str(self.root / 'no-programs'), PYTHONPATH=str(ROOT/'src'))
        p = subprocess.run([sys.executable, '-m', 'queuetie', 'defer', '01.01', '--reason', 'No Git'],
                           cwd=self.root, env=env, text=True, capture_output=True, timeout=30)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(Tracker(self.root).deferral('01.01')['mode'], 'indefinite')

    def test_indefinite_does_not_read_first_parent_history(self):
        self.with_git(); self.setup_tasks(); self.defer()
        with mock.patch('queuetie.tracker.git', side_effect=AssertionError('should not read commit ancestry')):
            self.assertIsNone(Tracker(self.root).deferral('01.01')['remaining_commits'])
            self.assertEqual(Tracker(self.root).plan()['pending_tasks'], 2)

    def test_reads_sync_and_completions_do_not_age_or_reset_indefinite_wait(self):
        self.setup_tasks(); self.defer()
        record = deepcopy(Tracker(self.root).state['deferrals']['01.01'])
        for _ in range(3):
            change_state(self.root, 'sync')
        done_task(self.root, '01.02', no_message=True)
        before = self.files()
        for args in [('plan',), ('plan', '--ready'), ('status', '01.01'),
                     ('status', '01.01', '--context'), ('status', '01.01', '--dependencies'),
                     ('status', '01.01', '--history'), ('status', '--all'), ('check', '--generated')]:
            self.cli(*args)
        self.assertEqual(before, self.files())
        self.assertEqual(record, Tracker(self.root).state['deferrals']['01.01'])
        self.assertEqual(Tracker(self.root).plan()['pending_tasks'], 1)

    def test_git_commits_and_amend_do_not_expire_indefinite_wait(self):
        self.with_git(); self.setup_tasks(); self.defer()
        record = deepcopy(Tracker(self.root).state['deferrals']['01.01'])
        self.commit('Advance'); self.commit('Rewrite', amend=True)
        tracker = Tracker(self.root)
        self.assertEqual(tracker.deferral('01.01')['state'], 'deferred')
        self.assertIsNone(tracker.deferral('01.01')['history_note'])
        self.assertEqual(record, tracker.state['deferrals']['01.01'])

    def test_lifetime_flags_are_exclusive_even_when_argument_order_changes(self):
        self.setup_tasks(); before = self.files()
        for args in [('--indefinite', '--for-commits', '4'), ('--for-commits', '4', '--indefinite')]:
            self.cli('defer', '01.01', '--reason', 'Wait', *args, expected=2)
            self.assertEqual(before, self.files())
        with self.assertRaisesRegex(TaskError, 'choose exactly one'):
            self.defer(interval=3, indefinite=True)
        self.assertEqual(before, self.files())

    def test_invalid_reason_or_lifetime_never_writes(self):
        self.setup_tasks(); before = self.files()
        for reason in ('', ' \t\n', 'bad\0reason', None, 3):
            with self.subTest(reason=reason), self.assertRaises(TaskError):
                self.defer(reason=reason)
        for interval in (True, False, 0, -1, 1.5, '3'):
            with self.subTest(interval=interval), self.assertRaises(TaskError):
                self.defer(interval=interval)
        with self.assertRaises(TaskError):
            self.defer(indefinite=1)
        self.assertEqual(before, self.files())

    def test_lifetime_options_cannot_be_silently_used_on_other_state_operations(self):
        self.setup_tasks(); before = self.files()
        for operation in ('sync', 'select', 'undefer'):
            with self.subTest(operation=operation), self.assertRaisesRegex(TaskError, 'only defer'):
                change_state(self.root, operation, ident='01.01', interval=1)
        self.assertEqual(before, self.files())

    def test_active_joint_unit_is_guarded_until_selection_is_explicitly_cleared(self):
        self.setup_tasks()
        edit_task(self.root, '01.01', changes={'unit': 'pair'})
        edit_task(self.root, '01.02', changes={'unit': 'pair'})
        change_state(self.root, 'select', ident='01.01')
        before = self.files()
        with self.assertRaisesRegex(TaskError, 'active work unit'):
            self.defer('01.02')
        self.assertEqual(before, self.files())
        change_state(self.root, 'select', clear=True)
        self.defer('01.02')
        with self.assertRaisesRegex(TaskError, 'deferral'):
            change_state(self.root, 'select', ident='01.01')

    def test_optional_wait_needs_opt_in_but_cancellation_does_not(self):
        initialize(self.root, optional_groups=['90'])
        add_task(self.root, '90.01', title='Optional')
        before = self.files()
        with self.assertRaisesRegex(TaskError, 'optional'):
            self.defer('90.01')
        self.assertEqual(before, self.files())
        self.defer('90.01', include_optional=True)
        self.assertEqual(Tracker(self.root).plan()['deferred'], [])
        self.assertEqual(Tracker(self.root, include_optional=True).plan()['deferred'][0]['mode'], 'indefinite')
        change_state(self.root, 'undefer', ident='90.01')
        self.assertFalse(Tracker(self.root).state['deferrals'])
        self.assertEqual(len(self.history('90.01')['deferral_history']), 2)

    def test_missing_completed_and_removed_tasks_cannot_be_deferred(self):
        self.setup_tasks()
        done_task(self.root, '01.01', no_message=True)
        remove_tasks(self.root, ['01.02'])
        before = self.files()
        for ident in ('01.01', '01.02', '99.99'):
            with self.subTest(ident=ident), self.assertRaises(TaskError):
                self.defer(ident)
        self.assertEqual(before, self.files())

    def test_completed_wait_can_be_explicitly_cleared_without_removing_evidence(self):
        self.setup_tasks(); self.defer()
        record = deepcopy(Tracker(self.root).state['deferrals']['01.01'])
        done_task(self.root, '01.01', message='Actually completed while postponed.')
        journal = (self.root/'DONE.md').read_bytes()
        self.assertEqual(self.history()['retained_deferral'], record)
        self.assertFalse(any(r['task']=='01.01' for r in Tracker(self.root).plan()['deferred']))
        change_state(self.root, 'undefer', ident='01.01')
        self.assertEqual(journal, (self.root/'DONE.md').read_bytes())
        self.assertEqual(self.history()['deferral_history'][-1]['record'], record)
        self.cli('check', '--generated', '--strict-evidence')

    def test_no_fake_count_appears_in_human_views_or_generated_todo(self):
        self.setup_tasks(); self.defer()
        for args in [('plan',), ('plan', '--ready'), ('status', '01.01'), ('status', '01.01', '--context')]:
            output = self.cli(*args).stdout
            self.assertIn('until explicitly undeferred', output)
            self.assertNotIn('None commits', output)
            self.assertNotIn('0 commits', output)
        todo = (self.root/'TODO.md').read_text()
        self.assertIn('until explicitly undeferred', todo)
        self.assertNotIn('None commits', todo)
        self.assertEqual(self.cli('plan', '--id').stdout.strip(), '01.02')

    def test_custom_paths_unicode_and_crlf_canonical_files_are_unchanged_by_waiting(self):
        initialize(self.root, paths={'tasks':'planning/All.md', 'todo':'views/Open.md',
                                    'done':'history/Done.md', 'state':'state/Queue.json'})
        add_task(self.root, '01.01', title='Café 雪')
        tasks = self.root/'planning/All.md'; tasks.write_bytes(tasks.read_bytes().replace(b'\n', b'\r\n'))
        journal = self.root/'history/Done.md'; journal.write_bytes(journal.read_bytes()+b'\r\nHandwritten notes.\r\n')
        preserved = (tasks.read_bytes(), journal.read_bytes())
        self.defer(reason='Attendre la révision 雪.\nDo not infer completion.')
        self.assertEqual(preserved, (tasks.read_bytes(), journal.read_bytes()))
        self.assertIn('../planning/All.md#todo-01-01', (self.root/'views/Open.md').read_text())
        self.cli('check', '--generated')


class DeferralPlanningTests(WaitingCase):
    def test_sequence_filler_never_virtually_completes_manual_wait(self):
        self.setup_tasks()
        change_sequence(self.root, 'add', 'delivery', title='Sequence', items=['01.01','01.02'])
        self.defer()
        tracker = Tracker(self.root)
        plan = tracker.plan(10)
        self.assertEqual([r['tasks'] for r in plan['forecast']], [['01.01']])
        self.assertTrue(plan['forecast'][0]['fallback'])
        self.assertFalse(plan['forecast'][0]['ready_now'])
        self.assertEqual(plan['pending_tasks'], 2)
        self.assertNotEqual(self.cli('plan', '--id').stdout.strip(), 'no_task')
        self.assertTrue(self.cli('plan', '--id').stderr)
        change_state(self.root, 'undefer', ident='01.01')
        self.assertEqual([r['tasks'] for r in Tracker(self.root).plan()['forecast']], [['01.01'], ['01.02']])

    def test_blocked_manual_wait_remains_blocked_after_explicit_cancellation(self):
        self.setup_tasks(); edit_task(self.root, '01.01', changes={'requires':['01.02']})
        self.defer()
        self.assertEqual(Tracker(self.root).status('01.01')['status'], 'blocked')
        change_state(self.root, 'undefer', ident='01.01')
        self.assertEqual(Tracker(self.root).status('01.01')['status'], 'blocked')
        with self.assertRaisesRegex(TaskError, 'prerequisites'):
            change_state(self.root, 'select', ident='01.01')

    def test_finite_waits_precede_manual_filler_with_stable_priority_order(self):
        self.with_git(); self.setup_tasks()
        add_task(self.root, '01.03', title='Sooner', priority=999)
        add_task(self.root, '01.04', title='Urgent indefinite', priority=1)
        self.defer('01.01', interval=9)
        self.defer('01.02'); self.defer('01.03', interval=2); self.defer('01.04')
        plan = Tracker(self.root).plan()
        self.assertEqual([r['tasks'] for r in plan['forecast']], [['01.03'],['01.01'],['01.04'],['01.02']])
        self.assertEqual([r['remaining_commits'] for r in plan['forecast']], [2,9,None,None])
        self.assertTrue(all(r['fallback'] for r in plan['forecast']))
        self.assertEqual(plan['queue_status'], 'ineligible')
        self.assertEqual(plan['total_pending_tasks'], 4)

    def test_mixed_joint_unit_stays_manual_until_indefinite_member_is_cleared(self):
        self.with_git(); self.setup_tasks()
        for ident in ('01.01','01.02'): edit_task(self.root, ident, changes={'unit':'joint'})
        add_task(self.root, '01.03', title='Finite independent')
        self.defer('01.01', interval=1); self.defer('01.02'); self.defer('01.03', interval=3)
        self.commit()
        plan = Tracker(self.root).plan()
        self.assertEqual([r['tasks'] for r in plan['forecast']], [['01.03'],['01.01','01.02']])
        self.assertIsNone(plan['forecast'][-1]['remaining_commits'])
        change_state(self.root, 'undefer', ident='01.02')
        row = Tracker(self.root).plan()['forecast'][0]
        self.assertEqual(row['tasks'], ['01.01','01.02'])
        self.assertTrue(row['ready_now']); self.assertFalse(row['fallback'])

    def test_hypothetical_dependency_inspection_does_not_release_deferral(self):
        self.setup_tasks(); edit_task(self.root, '01.02', changes={'requires':['01.01']})
        self.defer('01.02')
        report = Tracker(self.root).status('01.01', dependencies=True)
        effect = report['hypothetical_completion']
        self.assertEqual(effect['newly_selectable_units'], [])
        self.assertEqual(effect['newly_prerequisite_ready_units'][0]['tasks'], ['01.02'])
        self.assertEqual(report['dependants'][0]['deferrals'][0]['mode'], 'indefinite')
        self.assertIsNone(report['dependants'][0]['deferrals'][0]['remaining_commits'])


class DeferralHistoryTests(WaitingCase):
    def test_mode_changes_preserve_every_prior_rationale_and_actual_commit(self):
        head = self.with_git(); self.setup_tasks(); self.defer(reason='First indefinite')
        self.defer(reason='Reconsider after commits', interval=2)
        self.commit('Advance to second anchor')
        self.defer(reason='Back to indefinite')
        tracker = Tracker(self.root); record = tracker.state['deferrals']['01.01']
        self.assertEqual([mode(row) for row in record['history']], ['indefinite','commits'])
        self.assertEqual(record['history'][0]['at_commit'], head)
        self.assertEqual(record['history'][1]['for_commits'], 2)
        before = deepcopy(record)
        change_state(self.root, 'undefer', ident='01.01')
        history = self.history()['deferral_history']
        self.assertEqual([r['operation'] for r in history], ['defer','defer','defer','undefer'])
        self.assertEqual(history[-1]['record'], before)
        self.assertNotIn('01.01', Tracker(self.root).state['deferrals'])

    def test_cancellation_and_later_redeferral_keep_prior_history(self):
        self.setup_tasks(); self.defer(reason='First wait')
        change_state(self.root, 'undefer', ident='01.01')
        self.defer(reason='Second wait')
        history = self.history()['deferral_history']
        self.assertEqual([r['operation'] for r in history], ['defer','undefer','defer'])
        self.assertEqual(history[1]['record']['reason'], 'First wait')
        self.assertEqual(history[2]['record']['reason'], 'Second wait')
        detached = self.history(); detached['deferral_history'][0]['record']['reason'] = 'Mutation'
        self.assertEqual(self.history()['deferral_history'][0]['record']['reason'], 'First wait')

    def test_removal_and_restoration_retain_history_without_resurrecting_wait(self):
        self.setup_tasks(); self.defer(reason='First reason'); self.defer(reason='Latest reason')
        record = deepcopy(Tracker(self.root).state['deferrals']['01.01'])
        remove_tasks(self.root, ['01.01'])
        self.assertEqual(self.history()['retained_deferral'], record)
        restore_task(self.root, '01.01')
        self.assertIsNone(Tracker(self.root).deferral('01.01'))
        self.assertIsNone(Tracker(self.root).state['current'])
        self.assertEqual(len(self.history()['deferral_history']), 2)
        # Removal and restore change membership, so scope history (schema 11) starts.
        self.assertGreaterEqual(Tracker(self.root).state['schema'], 6)
        self.defer(reason='Explicitly postponed again')
        self.assertEqual(len(self.history()['deferral_history']), 3)
        self.cli('check', '--generated', '--strict-evidence')

    def test_reopen_and_done_preserve_state_six_and_scheduling_history(self):
        self.setup_tasks(); legacy_state(self.root); self.defer()
        done_task(self.root, '01.01', no_message=True)
        reopen_task(self.root, '01.01', reason='Needs follow-up')
        self.assertEqual(Tracker(self.root).state['schema'], 6)
        self.assertEqual(Tracker(self.root).status('01.01')['status'], 'deferred')
        change_state(self.root, 'undefer', ident='01.01')
        done_task(self.root, '01.01', no_message=True)
        history = self.history()
        self.assertEqual([r['operation'] for r in history['history']], ['done','reopen','done'])
        self.assertEqual([r['operation'] for r in history['deferral_history']], ['defer','undefer'])
        self.cli('check', '--generated', '--strict-evidence')

    def test_existing_untagged_commit_records_are_read_without_rewrite(self):
        self.setup_tasks()
        state_path = self.root/'task-state.json'
        state = json.loads(state_path.read_text())
        old = dict(reason='Legacy wait', at_commit='a'*40, for_commits=5, history=[])
        state['deferrals']['01.01'] = old
        state_path.write_text(json.dumps(state)+'\n')
        before = self.files()
        tracker = Tracker(self.root)
        self.assertEqual(tracker.deferral('01.01')['mode'], 'commits')
        self.assertEqual(tracker.deferral('01.01')['state'], 'reconsider now')
        self.assertEqual(before, self.files())
        self.defer(reason='Now explicitly indefinite')
        self.assertEqual(Tracker(self.root).state['deferrals']['01.01']['history'], [
            {k:v for k,v in old.items() if k!='history'}])
        self.cli('undefer', '01.01')
        self.assertEqual(self.history()['deferral_history'][-1]['record']['history'][0]['reason'], 'Legacy wait')

    def test_upgrading_old_archives_keeps_original_definition_and_record(self):
        self.setup_tasks()
        self.cli('remove', '01.02')
        archive = deepcopy(Tracker(self.root).state['removed']['01.02'])
        self.defer()
        self.assertEqual(Tracker(self.root).state['removed']['01.02'], archive)
        self.cli('restore', '01.02')
        self.cli('check', '--generated', '--strict-evidence')

    def test_first_parent_expiry_and_rewritten_anchor_keep_reconsideration_semantics(self):
        self.with_git(); self.setup_tasks(); self.defer(interval=2)
        self.git('checkout','-q','-b','side'); self.commit('Side one'); self.commit('Side two')
        self.git('checkout','-q','test-main'); self.git('merge','-q','--no-ff','side','-m','Merge side')
        self.assertEqual(Tracker(self.root).deferral('01.01')['remaining_commits'], 1)
        self.commit('One more')
        self.assertEqual(Tracker(self.root).deferral('01.01')['state'], 'reconsider now')
        self.defer(interval=3, reason='New anchor'); self.commit('Rewrite anchor', amend=True)
        before = self.files(); row = Tracker(self.root).deferral('01.01')
        self.assertEqual(row['state'], 'reconsider now'); self.assertIsNotNone(row['history_note'])
        self.assertEqual(before, self.files())


class DeferralValidationTests(WaitingCase):
    def test_invalid_tagged_records_fail_cleanly_without_mutation(self):
        self.setup_tasks(); self.defer()
        path = self.root/'task-state.json'; original = json.loads(path.read_text())
        cases = [('mode','date'), ('mode',[]), ('at_commit','HEAD'), ('for_commits',0),
                 ('for_commits',None), ('reason','\0'), ('history',[{}]), ('history','bad')]
        for field,value in cases:
            with self.subTest(field=field,value=value):
                state = deepcopy(original); state['deferrals']['01.01'][field] = value
                path.write_text(json.dumps(state)+'\n'); before = self.files()
                self.cli('status','01.01',expected=2)
                self.assertEqual(before,self.files())
        path.write_text(json.dumps(original)+'\n')
        self.cli('check','--generated')

    def test_tagged_records_require_new_schema_instead_of_silent_reinterpretation(self):
        self.setup_tasks(); self.defer()
        path = self.root/'task-state.json'; state = json.loads(path.read_text())
        state['schema'] = 5; del state['deferral_events']; path.write_text(json.dumps(state)+'\n')
        before = self.files(); self.cli('status',expected=2); self.assertEqual(before,self.files())

    def test_event_validation_rejects_invalid_history_and_provenance(self):
        self.setup_tasks(); self.defer()
        path = self.root/'task-state.json'; original = json.loads(path.read_text())
        for field,value in [('task','99.99'),('operation','done'),('recorded_at','2026-02-31T00:00:00+00:00'),
                            ('recorded_at',None),('head','bad'),('record',{}),('extra',1)]:
            with self.subTest(field=field):
                state = deepcopy(original); state['deferral_events'][0][field] = value
                path.write_text(json.dumps(state)+'\n'); before = self.files()
                self.cli('check',expected=2); self.assertEqual(before,self.files())
        state = deepcopy(original); state['deferral_events'][0]['head'] = 'a'*40
        path.write_text(json.dumps(state)+'\n'); self.cli('check',expected=2)

    def test_indefinite_archives_and_their_renewal_records_are_validated(self):
        self.setup_tasks(); self.defer(); remove_tasks(self.root,['01.01'])
        path = self.root/'task-state.json'; state = json.loads(path.read_text())
        state['removed']['01.01']['deferral']['for_commits'] = 5
        path.write_text(json.dumps(state)+'\n'); before = self.files()
        self.cli('status','01.01',expected=2); self.assertEqual(before,self.files())


class DeferralPublicationTests(WaitingCase):
    def test_failures_before_and_after_each_state_and_todo_write_are_repairable(self):
        for cancel in (False,True):
            for target in ('task-state.json','TODO.md'):
                for after in (False,True):
                    with self.subTest(cancel=cancel,target=target,after=after), tempfile.TemporaryDirectory() as temporary:
                        root=Path(temporary); initialize(root); add_task(root,'01.01',title='Wait')
                        if cancel: change_state(root,'defer',ident='01.01',reason='Wait')
                        preserved={name:(root/name).read_bytes() for name in ('TASKS.md','DONE.md')}
                        def writer(path,text):
                            if path.name==target and not after: raise OSError('injected deferral publication')
                            atomic_write(path,text)
                            if path.name==target and after: raise OSError('injected deferral publication')
                        with mock.patch('queuetie.operations.atomic_write',side_effect=writer):
                            with self.assertRaisesRegex(OSError,'injected'):
                                change_state(root,'undefer' if cancel else 'defer',ident='01.01',reason='Wait')
                        if target=='task-state.json' and not after:
                            change_state(root,'undefer' if cancel else 'defer',ident='01.01',reason='Wait')
                        else:
                            change_state(root,'sync')
                        tracker=Tracker(root)
                        self.assertEqual(tracker.deferral('01.01') is None,cancel)
                        self.assertEqual(len(tracker.state['deferral_events']),2 if cancel else 1)
                        self.assertEqual((root/'TODO.md').read_text(),tracker.markdown())
                        self.assertEqual(preserved,{name:(root/name).read_bytes() for name in preserved})

    def test_defer_retry_after_derived_write_failure_does_not_duplicate_history(self):
        self.setup_tasks()
        def writer(path,text):
            if path.name=='TODO.md':raise OSError('derived failure')
            atomic_write(path,text)
        with mock.patch('queuetie.operations.atomic_write',side_effect=writer):
            with self.assertRaises(OSError):self.defer()
        self.defer()
        self.assertEqual(len(self.history()['deferral_history']),1)
        self.cli('check','--generated')

    def test_external_catalogue_edit_during_wait_publication_is_not_overwritten(self):
        self.setup_tasks()
        original=atomic_write
        def writer(path,text):
            original(path,text)
            if path.name=='task-state.json':
                target=self.root/'TASKS.md';target.write_text(target.read_text()+'\nExternal review text.\n')
        with mock.patch('queuetie.operations.atomic_write',side_effect=writer):
            with self.assertRaises(TaskError):self.defer()
        self.assertIn('External review text.',(self.root/'TASKS.md').read_text())
        self.assertEqual(len(self.history()['deferral_history']),1)
        change_state(self.root,'sync')
        self.cli('check','--generated')

    def test_concurrent_independent_deferrals_and_cancellations_keep_every_record(self):
        self.setup_tasks()
        for n in range(3,7):add_task(self.root,f'01.{n:02}',title=f'Task {n}')
        env=dict(os.environ,PYTHONPATH=str(ROOT/'src'))
        for operation in ('defer','undefer'):
            processes=[]
            try:
                for n in range(1,7):
                    args=[sys.executable,'-m','queuetie',operation,f'01.{n:02}']
                    if operation=='defer':args+=['--reason',f'Reason {n}']
                    processes.append(subprocess.Popen(args,cwd=self.root,env=env,text=True,
                                                       stdout=subprocess.PIPE,stderr=subprocess.PIPE))
                for process in processes:
                    out,err=process.communicate(timeout=40)
                    self.assertEqual(process.returncode,0,out+err)
            finally:
                for process in processes:
                    if process.poll() is None:process.kill()
                    process.communicate()
        tracker=Tracker(self.root)
        self.assertEqual(tracker.state['deferrals'],{})
        self.assertEqual(len(tracker.state['deferral_events']),12)
        for n in range(1,7):
            history=tracker.status(f'01.{n:02}', history=True)['deferral_history']
            self.assertEqual([r['operation'] for r in history],['defer','undefer'])
            self.assertEqual(history[1]['record']['reason'],f'Reason {n}')
        self.cli('check','--generated')


if __name__ == '__main__':
    unittest.main()
