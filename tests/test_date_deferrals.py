"""UTC-date waiting over real project files, deterministic clocks and failure seams."""
from __future__ import annotations
from copy import deepcopy
from datetime import date, datetime, timezone, timedelta
import itertools
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest import mock

from queuetie import clock
from queuetie.deferrals import parse_until, wait_label, validate_record
from queuetie.errors import TaskError
from queuetie.lifecycle import reopen_task, restore_task
from queuetie.operations import add_task, change_state, done_task, edit_task, initialize, _updated
from queuetie.removal import remove_tasks
from queuetie.sequence_ops import change_sequence
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker
from test_deferrals import WaitingCase
from disposition_storage_support import legacy_state
from test_product import ROOT


class DateWaitingTests(WaitingCase):
    def wait(self, until='2099-02-28', ident='01.01', **kwargs):
        return self.defer(ident=ident, until=until, **kwargs)

    def test_exact_date_syntax_and_gregorian_validation(self):
        for value in ('2028-02-29', '2000-02-29', '0001-01-01', '9999-12-31'):
            self.assertEqual(parse_until(value).isoformat(), value)
        for value in (None, True, 20280101, {}, [], '2028-2-29', '20280229', '2028-W09-2',
                      '２０２８-０２-２９', ' 2028-02-29', '2028-02-29\n', '2027-02-29',
                      '2100-02-29', '0000-01-01', '10000-01-01', '2028-13-01',
                      '2028-02-29T12:00:00Z', 'tomorrow', '09/16/2026'):
            with self.subTest(value=value), self.assertRaises(TaskError):
                parse_until(value)

    def test_invalid_date_and_mode_combinations_do_not_create_lock_or_project(self):
        for kwargs in (dict(until='bad'), dict(until='2099-01-01', interval=2),
                       dict(until='2099-01-01', indefinite=True)):
            with self.subTest(kwargs=kwargs), self.assertRaises(TaskError) as raised:
                self.defer(**kwargs)
            self.assertEqual(raised.exception.code, 'invalid_arguments')
            self.assertEqual(list(self.root.iterdir()), [])
        for operation in ('select', 'undefer', 'sync'):
            with self.assertRaises(TaskError):
                change_state(self.root, operation, ident='01.01', until='2099-01-01')
        self.assertEqual(list(self.root.iterdir()), [])

    def test_cli_duration_modes_are_mutually_exclusive_in_both_orders(self):
        self.setup_tasks(); before = self.files()
        modes = [('--until', '2099-01-01'), ('--for-commits', '5'), ('--indefinite',)]
        for first, second in itertools.permutations(modes, 2):
            result = self.cli('defer', '01.01', '--reason', 'Wait', *first, *second, '--json', expected=2)
            self.assertEqual(json.loads(result.stderr)['error']['code'], 'invalid_arguments')
            self.assertEqual(self.files(), before)
        result = self.cli('defer', '01.01', '--reason', 'Wait', '--until', '2027-02-29', '--json', expected=2)
        self.assertEqual(json.loads(result.stderr)['error']['code'], 'invalid_arguments')
        self.assertEqual(self.files(), before)

    def test_new_record_has_explicit_utc_date_and_no_invented_git_duration(self):
        self.setup_tasks()
        legacy_state(self.root)  # a project from before scope history (38.02)
        row = json.loads(self.cli('defer', '01.01', '--until', '2099-02-28',
                                 '--reason', 'Waiting for café review', '--json').stdout)['data']['deferral']
        state = Tracker(self.root).state
        self.assertEqual(state['schema'], 6)
        self.assertEqual(state['deferrals']['01.01'], dict(mode='date', reason='Waiting for café review',
                         at_commit=None, until='2099-02-28', timezone='UTC', history=[]))
        self.assertEqual(row['timezone'], 'UTC'); self.assertEqual(row['state'], 'deferred')
        self.assertEqual(row['remaining_days'], (date(2099,2,28)-date.fromisoformat(row['evaluated_on'])).days)
        for key in ('for_commits','remaining_commits','elapsed_commits','at_commit','history_note'):
            self.assertIsNone(row[key])
        self.assertNotIn('for_commits', state['deferrals']['01.01'])
        self.assertFalse((self.root/'.git').exists())

    def test_date_wait_in_unborn_git_and_without_git_executable(self):
        self.git('init','-q','-b','test-main'); self.setup_tasks()
        self.wait(); self.assertIsNone(Tracker(self.root).deferral('01.01')['at_commit'])
        env = dict(os.environ, PATH=str(self.root/'no-programs'), PYTHONPATH=str(ROOT/'src'))
        p = subprocess.run([sys.executable,'-m','queuetie','defer','01.02','--reason','No Git',
                            '--until','2099-03-01','--json'], cwd=self.root,env=env,
                           text=True,capture_output=True,timeout=30)
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(json.loads(p.stdout)['data']['deferral']['mode'],'date')

    def test_before_on_and_after_date_use_clock_without_mutating_records(self):
        self.setup_tasks()
        with mock.patch('queuetie.clock.today_utc',return_value=date(2028,2,28)):
            self.wait('2028-02-29')
        before = self.files()
        for day, expected, remaining in [(date(2028,2,28),'deferred',1),
                                         (date(2028,2,29),'reconsider now',0),
                                         (date(2028,3,1),'reconsider now',0)]:
            with self.subTest(day=day), mock.patch('queuetie.clock.today_utc',return_value=day):
                tracker = Tracker(self.root)
                row = tracker.deferral('01.01')
                self.assertEqual((row['state'],row['remaining_days']), (expected,remaining))
                self.assertEqual(tracker.status('01.01')['selectable'],remaining==0)
                tracker.plan(100); tracker.inventory(); tracker.status('01.01',dependencies=True)
                self.assertEqual(before,self.files())

    def test_today_and_past_dates_are_explicit_immediate_reconsideration(self):
        self.setup_tasks()
        with mock.patch('queuetie.clock.today_utc',return_value=date(2028,3,1)):
            for until in ('2028-03-01','2028-02-29','0001-01-01'):
                row = self.wait(until).deferral('01.01')
                self.assertEqual(row['state'],'reconsider now')
                self.assertEqual(row['until'],until)
                self.assertIn('reconsider now',wait_label(row))
            change_state(self.root,'select',ident='01.01')
        self.assertEqual(Tracker(self.root).state['current']['task'],'01.01')

    def test_snapshot_captures_one_utc_day_for_every_item_and_staged_preview(self):
        self.setup_tasks(); self.wait('2028-03-01'); self.wait('2028-03-01',ident='01.02')
        with mock.patch('queuetie.clock.today_utc',side_effect=[date(2028,2,29),date(2028,3,1)]) as now:
            tracker = Tracker(self.root)
            for _ in range(3):
                self.assertEqual(tracker.deferral('01.01')['remaining_days'],1)
                self.assertEqual(tracker.deferral('01.02')['remaining_days'],1)
                self.assertTrue(all(row['fallback'] for row in tracker.plan()['forecast']))
                tracker.status('01.01', dependencies=True)
                self.assertEqual(_updated(tracker).today,date(2028,2,29))
            self.assertEqual(now.call_count,1)
            refreshed = Tracker(self.root)
            self.assertEqual(refreshed.deferral('01.01')['state'],'reconsider now')
            self.assertEqual(now.call_count,2)
        with mock.patch('queuetie.clock.today_utc',side_effect=[date(2028,2,29)]) as now:
            preview = edit_task(self.root,'01.01',changes={'title':'Revised'},dry_run=True)
            self.assertEqual(preview.preview['eligibility_changes'],[])
            self.assertEqual(now.call_count,1)

    def test_utc_midnight_clock_is_independent_of_dst_and_local_offset(self):
        # Fixed instants straddle UTC midnight and both US DST transitions;
        # no zone database or local timezone is required by the runtime.
        moments = [datetime(2028,2,29,23,59,59,tzinfo=timezone.utc),
                   datetime(2028,3,1,tzinfo=timezone.utc),
                   datetime(2028,3,12,1,59,tzinfo=timezone(timedelta(hours=-8))),
                   datetime(2028,3,12,3,0,tzinfo=timezone(timedelta(hours=-7))),
                   datetime(2028,11,5,1,30,tzinfo=timezone(timedelta(hours=-7))),
                   datetime(2028,11,5,1,30,tzinfo=timezone(timedelta(hours=-8))),
                   datetime(2028,3,1,0,30,tzinfo=timezone(timedelta(hours=14)))]
        for instant in moments:
            with self.subTest(instant=instant), mock.patch('queuetie.clock.datetime') as source:
                source.now.side_effect=lambda tz: instant.astimezone(tz)
                self.assertEqual(clock.today_utc(), instant.astimezone(timezone.utc).date())
                source.now.assert_called_once_with(timezone.utc)

    def test_reading_under_different_process_timezones_does_not_change_date_wait(self):
        self.setup_tasks(); self.wait()
        before = self.files(); rows=[]
        for tz in ('UTC0', 'PST8PDT', 'JST-9'):
            env=dict(os.environ,TZ=tz,PYTHONPATH=str(ROOT/'src'))
            p=subprocess.run([sys.executable,'-m','queuetie','status','01.01','--json'],
                             cwd=self.root,env=env,text=True,capture_output=True,timeout=30)
            self.assertEqual(p.returncode,0,p.stderr)
            rows.append(json.loads(p.stdout)['data']['deferrals'][0])
        self.assertTrue(all(row['until']=='2099-02-28' and row['timezone']=='UTC' for row in rows))
        # Runs may cross a real UTC midnight; only equal captured days imply equal evaluations.
        for a,b in zip(rows,rows[1:]):
            if a['evaluated_on']==b['evaluated_on']: self.assertEqual(a,b)
        self.assertEqual(before,self.files())

    def test_clock_rollback_re_evaluates_without_resetting_record_or_history(self):
        self.setup_tasks(); self.wait('2028-03-01'); before=self.files()
        for day,state in [(date(2028,3,1),'reconsider now'),(date(2028,2,29),'deferred')]:
            with mock.patch('queuetie.clock.today_utc',return_value=day):
                self.assertEqual(Tracker(self.root).deferral('01.01')['state'],state)
        self.assertEqual(before,self.files())

    def test_git_history_is_not_consulted_or_used_to_age_date_waits(self):
        self.with_git(); self.setup_tasks()
        with mock.patch('queuetie.clock.today_utc',return_value=date(2028,2,28)):
            original=self.wait('2028-03-01').deferral('01.01')
            self.commit(); self.commit('Amend unrelated commit',amend=True)
            with mock.patch('queuetie.tracker.git',side_effect=AssertionError('date read consulted ancestry')):
                tracker=Tracker(self.root)
                self.assertEqual(tracker.deferral('01.01'),original)
                tracker.plan(); tracker.markdown()

    def test_future_date_keeps_sequence_successors_blocked_without_forecast_aging(self):
        self.setup_tasks()
        change_sequence(self.root,'add','delivery',title='Delivery',items=['01.01','01.02'])
        with mock.patch('queuetie.clock.today_utc',return_value=date(2028,2,28)):
            self.wait('2028-02-29')
            tracker=Tracker(self.root); before=self.files()
            plan=tracker.plan(100)
            self.assertEqual([r['tasks'] for r in plan['forecast']],[['01.01']])
            self.assertTrue(plan['forecast'][0]['fallback'])
            self.assertFalse(tracker.status('01.02')['selectable'])
            self.assertIn('2028-02-29 at 00:00 UTC',tracker.markdown())
            with self.assertRaises(TaskError): change_state(self.root,'select',ident='01.01')
            self.assertEqual(before,self.files())
        with mock.patch('queuetie.clock.today_utc',return_value=date(2028,2,29)):
            tracker=Tracker(self.root)
            self.assertEqual([r['tasks'] for r in tracker.plan()['forecast']],[['01.01'],['01.02']])
            self.assertFalse(tracker.status('01.02')['selectable'])
            change_state(self.root,'select',ident='01.01')

    def test_completing_other_work_and_sync_do_not_advance_the_calendar(self):
        self.setup_tasks()
        with mock.patch('queuetie.clock.today_utc',return_value=date(2028,2,28)):
            first=self.wait('2028-03-01').deferral('01.01')
            done_task(self.root,'01.02',no_message=True)
            for _ in range(3): change_state(self.root,'sync')
            self.assertEqual(Tracker(self.root).deferral('01.01'),first)
            self.assertEqual(len(self.history()['deferral_history']),1)

    def test_mixed_joint_waits_use_conjunction_and_latest_date_not_fake_commits(self):
        self.with_git(); self.setup_tasks()
        for ident in ('01.01','01.02'): edit_task(self.root,ident,changes={'unit':'pair'})
        with mock.patch('queuetie.clock.today_utc',return_value=date(2028,2,28)):
            self.wait('2028-02-29'); self.defer('01.02',interval=3)
            row=Tracker(self.root).plan()['forecast'][0]
            self.assertIsNone(row['remaining_commits'])
            self.assertEqual(wait_label(row),'3 commits remaining and until 2028-02-29 at 00:00 UTC')
            self.wait('2028-03-02',ident='01.02')
            self.assertEqual(wait_label(Tracker(self.root).plan()['forecast'][0]),'until 2028-03-02 at 00:00 UTC')
            self.defer('01.02')
            self.assertIn('and until explicitly undeferred',wait_label(Tracker(self.root).plan()['forecast'][0]))
        with mock.patch('queuetie.clock.today_utc',return_value=date(2028,3,3)):
            self.assertEqual(Tracker(self.root).status('01.01')['status'],'deferred')
            self.assertEqual(wait_label(Tracker(self.root).plan()['forecast'][0]),'until explicitly undeferred')

    def test_expired_date_does_not_hide_a_remaining_joint_commit_lifetime(self):
        self.with_git(); self.setup_tasks()
        for ident in ('01.01','01.02'): edit_task(self.root,ident,changes={'unit':'pair'})
        self.wait('0001-01-01'); self.defer('01.02',interval=3)
        row=Tracker(self.root).plan()['forecast'][0]
        self.assertEqual(row['remaining_commits'],3)
        self.assertEqual(wait_label(row),'3 commits remaining')
        self.assertFalse(Tracker(self.root).status('01.01')['selectable'])

    def test_incomparable_clock_buckets_and_date_sort_are_deterministic(self):
        self.with_git(); self.setup_tasks()
        for n in range(3,7): add_task(self.root,f'01.{n:02}',title=f'Work {n}')
        self.wait('2099-03-01'); self.wait('2099-02-28',ident='01.02')
        self.defer('01.03',interval=5); self.defer('01.04')
        for ident in ('01.05','01.06'): edit_task(self.root,ident,changes={'unit':'mixed'})
        self.wait('2099-02-01',ident='01.05'); self.defer('01.06',interval=1)
        plan=Tracker(self.root).plan()
        self.assertEqual([r['tasks'] for r in plan['forecast']],
                         [['01.03'],['01.02'],['01.01'],['01.05','01.06'],['01.04']])
        self.assertTrue(all(row['fallback'] for row in plan['forecast']))

    def test_shell_completion_discovers_until_flag_and_date_eligibility_without_writes(self):
        from queuetie.shell_completion import suggest
        self.setup_tasks(); self.wait('2028-03-01')
        before=self.files(); prefix=['--root',str(self.root)]
        self.assertIn('--until',suggest(['defer','--u']))
        self.assertEqual(suggest([*prefix,'defer','01.01','--until','']),[])
        with mock.patch('queuetie.clock.today_utc',return_value=date(2028,2,29)):
            self.assertNotIn('01.01',suggest([*prefix,'select','']))
        with mock.patch('queuetie.clock.today_utc',return_value=date(2028,3,1)):
            self.assertIn('01.01',suggest([*prefix,'select','']))
        self.assertEqual(before,self.files())

    def test_active_optional_completed_and_unknown_target_guards_remain(self):
        self.setup_tasks(); change_state(self.root,'select',ident='01.01')
        with self.assertRaises(TaskError): self.wait()
        change_state(self.root,'select',clear=True)
        initialize(self.root,optional_groups=['90']); add_task(self.root,'90.01',title='Optional')
        with self.assertRaises(TaskError): self.wait(ident='90.01')
        self.wait(ident='90.01',include_optional=True)
        change_state(self.root,'undefer',ident='90.01')
        done_task(self.root,'01.02',no_message=True)
        for ident in ('01.02','99.99'):
            with self.assertRaises(TaskError): self.wait(ident=ident)
        remove_tasks(self.root,['01.01'])
        with self.assertRaises(TaskError): self.wait()

    def test_renewal_mode_changes_cancel_and_lifecycle_keep_recorded_rationales(self):
        self.with_git(); self.setup_tasks()
        self.wait(reason='Date rationale café'); self.defer(interval=3,reason='Commit rationale')
        self.defer(reason='Manual rationale'); self.wait('2099-03-01',reason='Revised date')
        previous=Tracker(self.root).state['deferrals']['01.01']
        self.assertEqual([r['mode'] for r in previous['history']],['date','commits','indefinite'])
        change_state(self.root,'undefer',ident='01.01')
        done_task(self.root,'01.01',message='Delivered')
        reopen_task(self.root,'01.01',reason='Regression')
        remove_tasks(self.root,['01.01']); restore_task(self.root,'01.01')
        tracker=Tracker(self.root)
        self.assertIsNone(tracker.deferral('01.01'))
        history=tracker.status('01.01',history=True)['deferral_history']
        self.assertEqual([r['operation'] for r in history],['defer']*4+['undefer'])
        self.assertEqual(history[-1]['record'],previous)
        self.assertIn('2099-03-01 at 00:00 UTC',self.cli('status','01.01','--history').stdout)

    def test_removed_date_archive_is_retained_but_restore_does_not_resurrect_wait(self):
        self.setup_tasks(); self.wait()
        record=deepcopy(Tracker(self.root).state['deferrals']['01.01'])
        journal=(self.root/'DONE.md').read_bytes()
        remove_tasks(self.root,['01.01'])
        self.assertEqual(Tracker(self.root).state['removed']['01.01']['deferral'],record)
        restore_task(self.root,'01.01')
        self.assertIsNone(Tracker(self.root).deferral('01.01'))
        self.assertEqual((self.root/'DONE.md').read_bytes(),journal)
        self.cli('check','--generated','--strict-evidence')

    def test_retry_after_expiry_is_idempotent_without_rearming_or_duplication(self):
        self.setup_tasks()
        with mock.patch('queuetie.clock.today_utc',return_value=date(2028,2,28)):
            self.wait('2028-02-29',reason='Review')
        state=(self.root/'task-state.json').read_bytes()
        with mock.patch('queuetie.clock.today_utc',return_value=date(2028,3,1)):
            updated=self.wait('2028-02-29',reason='Review')
            self.assertEqual(updated.deferral('01.01')['state'],'reconsider now')
            self.assertEqual((self.root/'task-state.json').read_bytes(),state)
            before=self.files(); self.wait('2028-02-29',reason='Review')
            self.assertEqual(before,self.files())

    def test_check_detects_stale_todo_after_date_boundary_then_sync_repairs_only_view(self):
        self.setup_tasks()
        with mock.patch('queuetie.clock.today_utc',return_value=date(2028,2,28)):
            self.wait('2028-02-29')
        before={name:(self.root/name).read_bytes() for name in ('TASKS.md','DONE.md','task-state.json')}
        with mock.patch('queuetie.clock.today_utc',return_value=date(2028,2,29)):
            tracker=Tracker(self.root)
            self.assertNotEqual((self.root/'TODO.md').read_text(),tracker.markdown())
            from queuetie.cli import main
            with mock.patch('sys.stderr'):
                self.assertEqual(main(['--root',str(self.root),'check','--generated']),2)
            change_state(self.root,'sync')
            self.assertEqual((self.root/'TODO.md').read_text(),Tracker(self.root).markdown())
        self.assertEqual(before,{name:(self.root/name).read_bytes() for name in before})

    def test_corrupt_current_historical_and_archive_dates_fail_without_changes(self):
        self.setup_tasks(); self.wait()
        path=self.root/'task-state.json'; original=json.loads(path.read_text())
        for field,value in [('until','2027-02-29'),('until','20280101'),('timezone','local'),
                            ('timezone',[]),('for_commits',1),('at_commit','HEAD')]:
            for location in ('current','history','event'):
                with self.subTest(field=field,location=location):
                    state=deepcopy(original)
                    record=state['deferrals']['01.01'] if location!='event' else state['deferral_events'][0]['record']
                    if location=='history':
                        old={k:v for k,v in record.items() if k!='history'}
                        record['history']=[old]; record=old
                    record[field]=value; path.write_text(json.dumps(state)+'\n'); before=self.files()
                    with self.assertRaises(TaskError): Tracker(self.root)
                    self.assertEqual(before,self.files())
        path.write_text(json.dumps(original)+'\n'); remove_tasks(self.root,['01.01'])
        state=json.loads(path.read_text()); state['removed']['01.01']['deferral']['until']='2027-02-29'
        path.write_text(json.dumps(state)+'\n'); before=self.files()
        with self.assertRaises(TaskError): Tracker(self.root)
        self.assertEqual(before,self.files())

    def test_date_records_require_tagged_schema_and_explicit_timezone(self):
        record=dict(mode='date',reason='Wait',until='2099-01-01',timezone='UTC',at_commit=None,history=[])
        validate_record('01.01',record,history=True,tagged=True)
        with self.assertRaises(TaskError): validate_record('01.01',record,history=True,tagged=False)
        for field in ('mode','until','timezone'):
            invalid={k:v for k,v in record.items() if k!=field}
            with self.assertRaises(TaskError): validate_record('01.01',invalid,history=True,tagged=True)

    def test_reads_do_not_create_a_missing_lock_and_keep_custom_crlf_files(self):
        initialize(self.root,paths={'tasks':'plans/Tasks.md','done':'notes/Done.md','todo':'views/Todo.md'})
        add_task(self.root,'01.01',title='Café')
        for name in ('plans/Tasks.md','notes/Done.md'):
            p=self.root/name;p.write_bytes(p.read_bytes().replace(b'\n',b'\r\n'))
        canonical={name:(self.root/name).read_bytes() for name in ('plans/Tasks.md','notes/Done.md')}
        self.wait(); (self.root/'.task-state.lock').unlink()
        before=self.files()
        for args in [('status','01.01'),('status','01.01','--history'),('status','01.01','--context'),
                     ('status','01.01','--dependencies'),('plan',),('plan','--ready'),('check','--generated')]:
            text=self.cli(*args).stdout
            self.assertNotIn('None commits',text)
            self.assertEqual(before,self.files())
            self.assertFalse((self.root/'.task-state.lock').exists())
        self.assertEqual(canonical,{name:(self.root/name).read_bytes() for name in canonical})
        self.assertIn('../plans/Tasks.md#todo-01-01',(self.root/'views/Todo.md').read_text())

    def test_deferral_state_todo_failures_recover_with_one_retained_event(self):
        for cancel,target,after in itertools.product((False,True),('task-state.json','TODO.md'),(False,True)):
            with self.subTest(cancel=cancel,target=target,after=after), tempfile.TemporaryDirectory() as directory:
                root=Path(directory); initialize(root); add_task(root,'01.01',title='Date wait')
                if cancel: change_state(root,'defer',ident='01.01',reason='Wait',until='2099-01-01')
                preserved={name:(root/name).read_bytes() for name in ('TASKS.md','DONE.md')}
                def write(path,text):
                    if path.name==target and not after: raise OSError('date publication failure')
                    atomic_write(path,text)
                    if path.name==target and after: raise OSError('date publication failure')
                kwargs=dict(ident='01.01') if cancel else dict(ident='01.01',reason='Wait',until='2099-01-01')
                with mock.patch('queuetie.operations.atomic_write',side_effect=write), self.assertRaises(OSError):
                    change_state(root,'undefer' if cancel else 'defer',**kwargs)
                if target=='task-state.json' and not after:
                    change_state(root,'undefer' if cancel else 'defer',**kwargs)
                else:
                    change_state(root,'sync')
                tracker=Tracker(root)
                self.assertEqual(tracker.deferral('01.01') is None,cancel)
                self.assertEqual(len(tracker.state['deferral_events']),2 if cancel else 1)
                self.assertEqual((root/'TODO.md').read_text(),tracker.markdown())
                self.assertEqual(preserved,{name:(root/name).read_bytes() for name in preserved})

    def test_recovery_of_interrupted_completion_and_reopen_keeps_date_history(self):
        self.setup_tasks(); self.wait()
        # Advisory waiting does not veto verified completion. Recovery finishes
        # only the explicit receipt, not inferred work or calendar events.
        def write(path,text):
            atomic_write(path,text)
            if path.name=='TASKS.md': raise OSError('publication interrupted')
        with mock.patch('queuetie.operations.atomic_write',side_effect=write), self.assertRaises(OSError):
            done_task(self.root,'01.01',no_message=True)
        change_state(self.root,'sync')
        self.assertTrue(Tracker(self.root).tasks['01.01'].done)
        with mock.patch('queuetie.operations.atomic_write',side_effect=write), self.assertRaises(OSError):
            reopen_task(self.root,'01.01',reason='Investigate regression')
        change_state(self.root,'sync')
        tracker=Tracker(self.root)
        self.assertFalse(tracker.tasks['01.01'].done)
        # This wait was never cancelled; reopening preserves its original date,
        # just as it preserves other uncancelled deferrals. No renewal is created.
        self.assertEqual(tracker.deferral('01.01')['until'], '2099-02-28')
        self.assertEqual(len(tracker.state['deferral_events']), 1)
        self.assertEqual(tracker.status('01.01',history=True)['deferral_history'][0]['record']['until'],'2099-02-28')
        self.cli('check','--generated','--strict-evidence')

    def test_concurrent_date_writers_preserve_all_independent_events(self):
        self.setup_tasks()
        for n in range(3,7): add_task(self.root,f'01.{n:02}',title=f'Work {n}')
        env=dict(os.environ,PYTHONPATH=str(ROOT/'src')); children=[]
        try:
            for n in range(1,7):
                children.append(subprocess.Popen([sys.executable,'-m','queuetie','defer',f'01.{n:02}',
                   '--until',f'2099-03-{n:02}','--reason',f'Review {n}'],cwd=self.root,env=env,
                   stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True))
            for child in children:
                out,err=child.communicate(timeout=40); self.assertEqual(child.returncode,0,out+err)
        finally:
            for child in children:
                if child.poll() is None: child.kill()
                child.communicate()
        tracker=Tracker(self.root)
        self.assertEqual(len(tracker.state['deferral_events']),6)
        self.assertEqual({i:r['until'] for i,r in tracker.state['deferrals'].items()},
                         {f'01.{n:02}':f'2099-03-{n:02}' for n in range(1,7)})
        self.cli('check','--generated','--strict-evidence')

    def test_external_edit_during_date_publication_is_retained_not_overwritten(self):
        self.setup_tasks()
        def write(path,text):
            atomic_write(path,text)
            if path.name=='task-state.json':
                p=self.root/'TASKS.md'; p.write_text(p.read_text()+'\nExternal review comment.\n')
        with mock.patch('queuetie.operations.atomic_write',side_effect=write), self.assertRaises(TaskError):
            self.wait()
        self.assertIn('External review comment.',(self.root/'TASKS.md').read_text())
        self.assertEqual(len(Tracker(self.root).state['deferral_events']),1)
        self.wait()
        self.assertEqual(len(Tracker(self.root).state['deferral_events']),1)
        self.cli('check','--generated','--strict-evidence')
