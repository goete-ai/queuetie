"""Only three persisted defaults; every generated-view owner shares their resolution."""
from contextlib import redirect_stdout, redirect_stderr
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock
from queuetie.cli import main
from queuetie.config import Config, DEFAULTS
from queuetie.errors import TaskError
from queuetie.operations import initialize, add_task, edit_task, done_task, change_state
from queuetie.lifecycle import reopen_task, restore_task
from queuetie.removal import remove_tasks
from queuetie.sequence_ops import change_sequence
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker
from queuetie.validation import check_project


class DefaultsTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='queuetie defaults ');self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)

    def config(self,text='forecast_length = 2\npriority = 7\ngroup = "04"\n', *, paths=''):
        (self.root/'queuetie.toml').write_text('# Keep my formatting\nschema=1\n'+paths+'\n[defaults]\n'+text)

    def cli(self,*args,code=0):
        with redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err:
            try:r=main(['--root',str(self.root),*args,'--json'])
            except SystemExit as e:r=e.code
        self.assertEqual(r,code,out.getvalue()+err.getvalue())
        row=json.loads(out.getvalue() if r==0 else err.getvalue())
        return row['data'] if r==0 else row['error']

    def snapshot(self):
        return {str(p.relative_to(self.root)):(p.read_bytes(),p.stat().st_mtime_ns)
                for p in self.root.rglob('*') if p.is_file()}

    def test_absent_settings_and_partial_settings_use_builtins(self):
        self.assertEqual(Config.load(self.root).defaults,DEFAULTS)
        self.config('priority = 0\n');initialize(self.root)
        self.assertEqual(Config.load(self.root).defaults,{'priority':0,'forecast_length':10,'group':'01'})
        self.assertEqual(add_task(self.root,title='Default').added_task,'01.01')
        self.assertEqual(Tracker(self.root).tasks['01.01'].metadata['priority'],0)

    def test_three_defaults_apply_without_changing_existing_tasks(self):
        initialize(self.root);add_task(self.root,'01.01',title='Original',priority=55)
        definition=Tracker(self.root).tasks['01.01'].body
        self.config();initialize(self.root)
        for _ in range(4):self.cli('add','--title','Configured')
        tracker=Tracker(self.root)
        self.assertEqual(tracker.tasks['01.01'].body,definition)
        self.assertEqual(tracker.tasks['04.01'].metadata['priority'],7)
        self.assertEqual(len(tracker.plan()['forecast']),2)
        self.assertEqual(self.cli('status')['defaults'],{'forecast_length':2,'priority':7,'group':'04'})
        self.cli('check','--generated')

    def test_cli_priority_group_and_forecast_overrides_win(self):
        self.config();initialize(self.root)
        first=self.cli('add','--title','Override','--priority','0','--group','08')
        self.assertEqual(first['task'],'08.01');self.assertEqual(first['priority'],0)
        for i in range(4):add_task(self.root,title=str(i))
        self.assertEqual(len(self.cli('plan','--next','4')['forecast']),4)
        self.assertEqual(len(self.cli('plan')['forecast']),2)
        self.assertEqual(len(self.cli('plan','--id')['forecast']),1)
        self.cli('sync','--next','3');self.cli('check','--generated','--next','3')
        self.cli('check','--generated',code=2)
        self.cli('sync');self.cli('check','--generated')

    def test_explicit_identity_and_parent_override_group_but_not_priority(self):
        self.config();initialize(self.root)
        self.cli('add','01.20','--title','Explicit')
        child=self.cli('add','--parent','01.20','--title','Child')
        self.assertEqual(child['task'],'01.20.01');self.assertEqual(child['priority'],7)
        self.cli('add','01.21','--group','03','--title','Conflict',code=2)

    def test_nondefault_full_add_done_sync_check_cycle(self):
        self.config(paths='[files]\ntasks="planning/WORK.md"\ntodo="view/NEXT.md"\ndone="history/FINISHED.md"\n')
        self.cli('init')
        for n in range(5):self.cli('add','--title',f'Work {n}')
        self.cli('edit','04.01','--priority','2')
        self.cli('done','04.01','--no-message')
        self.cli('check','--generated','--strict-evidence')
        self.cli('sync');self.cli('check','--generated','--strict-evidence')
        self.assertEqual(len(self.cli('plan')['forecast']),2)
        self.assertIn('history/FINISHED.md',self.cli('status')['files']['done'])

    def test_all_mutation_renderers_use_configured_forecast(self):
        self.config();initialize(self.root)
        for n in range(5):add_task(self.root,title=f'Task {n}')
        operations=[lambda:edit_task(self.root,'04.01',changes={'priority':0}),
                    lambda:change_state(self.root,'select',ident='04.01'),
                    lambda:change_state(self.root,'select',clear=True),
                    lambda:change_state(self.root,'defer',ident='04.02',reason='Wait'),
                    lambda:change_state(self.root,'undefer',ident='04.02'),
                    lambda:done_task(self.root,'04.01',no_message=True),
                    lambda:reopen_task(self.root,'04.01',reason='Review'),
                    lambda:remove_tasks(self.root,['04.01']),
                    lambda:restore_task(self.root,'04.01'),
                    lambda:change_sequence(self.root,'add','delivery',title='Delivery',items=['04.01','04.02']),
                    lambda:change_sequence(self.root,'edit','delivery',title='Changed'),
                    lambda:change_sequence(self.root,'remove','delivery')]
        for fn in operations:
            fn();check_project(Tracker(self.root),generated=True)
            self.assertEqual(len(Tracker(self.root).plan()['forecast']),2)

    def test_invalid_defaults_never_publish_or_create_lock(self):
        for text in ('forecast_length=0','forecast_length=-1','forecast_length=true','forecast_length="2"',
                     'priority=-1','priority=false','priority=1.0','group=4','group="4"','group="０４"',
                     'group="G04"','new_setting=4'):
            with self.subTest(text=text):
                self.config(text);before=self.snapshot()
                with self.assertRaises(TaskError):initialize(self.root)
                self.assertEqual(self.snapshot(),before)
                self.assertFalse((self.root/'.task-state.lock').exists())

    def test_invalid_defaults_table_and_types_are_data_errors(self):
        for suffix in ('defaults=1','defaults=[]','defaults="text"'):
            (self.root/'queuetie.toml').write_text('schema=1\n'+suffix)
            with self.assertRaises(TaskError):Config.load(self.root)
        self.config('forecast_length=false')
        self.assertEqual(self.cli('status',code=2)['code'],'invalid_data')

    def test_repeated_initialization_preserves_raw_config_and_no_defaults_reset(self):
        self.config();raw=(self.root/'queuetie.toml').read_bytes()
        initialize(self.root);add_task(self.root,title='First')
        before=self.snapshot();initialize(self.root)
        self.assertEqual(self.snapshot(),before)
        self.assertEqual((self.root/'queuetie.toml').read_bytes(),raw)
        self.assertEqual(Config.load(self.root).defaults['group'],'04')

    def test_new_config_text_round_trips_all_three_settings(self):
        initialize(self.root)
        self.assertEqual(Config.load(self.root).defaults,DEFAULTS)
        self.assertIn('[defaults]',(self.root/'queuetie.toml').read_text())

    def test_preview_uses_defaults_without_reserving_id(self):
        self.config();initialize(self.root);before=self.snapshot()
        result=self.cli('add','--title','Preview','--dry-run')
        self.assertEqual(result['candidate_id'],'04.01')
        self.assertEqual(result['fields']['04.01']['priority']['after'],7)
        self.assertEqual(self.snapshot(),before)

    def test_config_change_after_completion_intent_is_a_recovery_conflict(self):
        self.config();initialize(self.root);add_task(self.root,title='First')
        def stop(path,text):
            atomic_write(path,text)
            if path.name=='DONE.md':raise OSError('injected')
        with mock.patch('queuetie.operations.atomic_write',side_effect=stop):
            with self.assertRaises(OSError):done_task(self.root,'04.01',no_message=True)
        original=(self.root/'queuetie.toml').read_bytes();self.config('forecast_length=3\n')
        before=self.snapshot()
        with self.assertRaises(TaskError) as error:change_state(self.root,'sync')
        self.assertEqual(error.exception.code,'conflict');self.assertEqual(self.snapshot(),before)
        (self.root/'queuetie.toml').write_bytes(original)
        change_state(self.root,'sync');check_project(Tracker(self.root),generated=True,strict_evidence=True)


if __name__=='__main__':unittest.main()
