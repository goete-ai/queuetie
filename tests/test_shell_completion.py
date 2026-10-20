"""Optional Bash lookup uses the real parser and readonly identities, never the wrapper."""
import argparse
from contextlib import redirect_stdout, redirect_stderr
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
from queuetie.cli import COMMANDS, build_parser
from queuetie.operations import initialize, add_task, done_task, change_state
from queuetie.removal import remove_tasks
from queuetie.sequence_ops import change_sequence
from queuetie.shell_completion import suggest, main

ROOT=Path(__file__).resolve().parents[1]
HELPER=ROOT/'src/queuetie/shell_completion.py'
ASSET=ROOT/'src/queuetie/shell/queuetie.bash'


class ShellCompletionTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='queuetie completion ');self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        initialize(self.root,optional_groups=['90'])
        add_task(self.root,'01.01',title='Completed')
        add_task(self.root,'01.02',title='Ready')
        add_task(self.root,'01.03',title='Blocked',requires=['01.02'])
        add_task(self.root,'02.01',title='Removed')
        add_task(self.root,'90.01',title='Optional')
        done_task(self.root,'01.01',no_message=True)
        remove_tasks(self.root,['02.01'])
        change_sequence(self.root,'add','delivery',title='Delivery',items=['01.02','01.03'])

    def snapshot(self):
        return {str(p.relative_to(self.root)):(p.read_bytes() if p.is_file() else None,p.stat().st_mtime_ns)
                for p in [self.root,*self.root.rglob('*')]}

    def words(self,*words):
        before=self.snapshot();result=suggest(['--root',str(self.root),*words])
        self.assertEqual(before,self.snapshot());return result

    def bash(self,*words):
        env=dict(os.environ,QUEUETIE_COMPLETION_PYTHON=sys.executable)
        env.pop('BASH_ENV',None);env.pop('ENV',None)
        script='source "$1"; shift; COMP_WORDS=("$@"); COMP_CWORD=$((${#COMP_WORDS[@]}-1)); _queuetie_complete; printf "%s\\0" "${COMPREPLY[@]}"'
        before=self.snapshot()
        p=subprocess.run(['bash','--noprofile','--norc','-c',script,'completion-test',str(ASSET),'queuetie',*words],
                         cwd=self.root,env=env,capture_output=True,timeout=30)
        self.assertEqual(p.returncode,0,p.stderr.decode());self.assertEqual(p.stderr,b'')
        self.assertEqual(before,self.snapshot())
        return [word.decode() for word in p.stdout.split(b'\0') if word]

    def test_root_verbs_equal_canonical_vocabulary(self):
        self.assertEqual(set(suggest([''])),set(COMMANDS))
        self.assertEqual(suggest(['sta']),['status'])
        self.assertNotIn('show',suggest(['']))

    def test_flag_completion_comes_from_each_actual_parser(self):
        parser=build_parser();commands=next(a.choices for a in parser._actions if isinstance(a,argparse._SubParsersAction))
        for command in COMMANDS:
            expected={o for a in commands[command]._actions if a.dest!='items' for o in a.option_strings if o.startswith('--')}
            self.assertEqual(set(suggest([command,'--'])),expected)

    def test_static_flags_and_choices_do_not_load_a_project(self):
        with mock.patch('queuetie.shell_completion.Tracker',side_effect=AssertionError('read')):
            self.assertIn('--dry-run',suggest(['done','--']))
            self.assertEqual(suggest(['status','--state','p']),['pending'])
            self.assertEqual(suggest(['status','--sort=pr']),['--sort=priority'])

    def test_claim_lookup_distinguishes_selectable_work_and_retained_leases(self):
        from queuetie.claim_operations import claim_task
        self.assertEqual(self.words('claim',''),['01.02'])
        claim_task(self.root,'01.02',claimant='agent.alpha')
        self.assertEqual(self.words('claim',''),[])
        self.assertEqual(self.words('renew','--claimant','agent.alpha',''),['01.02'])
        self.assertEqual(self.words('release','--claimant','other',''),[])
        self.assertEqual(self.words('takeover',''),[])
        self.assertEqual(self.words('takeover','--force',''),['01.02'])
        self.assertEqual(self.words('claim','--claimant','agent.'),['agent.alpha'])

    def test_rejection_resolution_options_kinds_and_live_link_targets(self):
        add_task(self.root,'G03.1',title='Gate')
        with mock.patch('queuetie.shell_completion.Tracker',side_effect=AssertionError('read')):
            self.assertEqual(suggest(['disposition','01.02','--to','rejected','--resolution','s']),['superseded-by'])
            self.assertEqual(suggest(['status','--rejected','--resolution','f']),['failed-attempt'])
        for command in ('add','disposition'):
            self.assertIn('--resolution',self.words(command,'--'))
            destination = '--disposition' if command == 'add' else '--to'
            self.assertEqual(self.words(command,destination,'planned','--resol'),[])
            targets = self.words(command,'01.02',destination,'rejected','--resolution','duplicate-of','--resolution-target','')
            self.assertIn('01.01',targets); self.assertNotIn('01.02',targets)
            self.assertNotIn('02.01',targets); self.assertNotIn('G03.1',targets)
        self.assertEqual(self.words('add','--sequence','--resol'),[])

    def test_task_candidates_are_relevant_to_the_transition(self):
        self.assertEqual(self.words('select',''),['01.02'])
        self.assertEqual(self.words('done',''),['01.02'])
        self.assertEqual(self.words('reopen',''),['01.01'])
        self.assertEqual(self.words('restore',''),['02.01'])
        self.assertEqual(self.words('remove',''),['01.02','01.03','90.01'])
        self.assertIn('01.01',self.words('remove','--allow-done',''))
        self.assertIn('02.01',self.words('status',''))
        self.assertNotIn('02.01',self.words('edit',''))
        self.assertEqual(self.words('add',''),[])

    def test_optional_work_is_suggested_only_when_enabled_for_selection(self):
        self.assertNotIn('90.01',self.words('select',''))
        self.assertIn('90.01',self.words('select','--include-optional',''))

    def test_active_and_waiting_candidates_respect_existing_guards(self):
        change_state(self.root,'select',ident='01.02')
        self.assertNotIn('01.02',self.words('defer',''))
        change_state(self.root,'select',clear=True)
        change_state(self.root,'defer',ident='01.02',reason='Wait')
        self.assertEqual(self.words('select',''),[])
        self.assertEqual(self.words('undefer',''),['01.02'])

    def test_sequence_names_and_sequence_options_are_not_task_options(self):
        for op in ('status','edit','remove'):
            self.assertEqual(self.words(op,'--sequence','del'),['delivery'])
        self.assertEqual(self.words('add','--sequence',''),[])
        self.assertEqual(self.words('remove','--sequence','delivery',''),[])
        options=self.words('edit','--sequence','delivery','--')
        self.assertIn('--items',options);self.assertIn('--dry-run',options)
        self.assertNotIn('--priority',options);self.assertNotIn('--requires',options)
        self.assertEqual(self.words('add','--in-sequence','d'),['delivery'])

    def test_native_next_has_no_task_operand_and_aliases_are_task_metadata(self):
        self.assertIn('next', self.words('n'))
        self.assertEqual(self.words('next', ''), [])
        self.assertIn('--aliases', self.words('edit', '01.02', '--ali'))
        self.assertNotIn('--aliases', self.words('edit', '--sequence', 'delivery', '--ali'))

    def test_items_and_prerequisites_do_not_repeat_used_or_self_ids(self):
        self.assertNotIn('01.02',self.words('edit','01.02','--requires',''))
        self.assertNotIn('01.02',self.words('edit','--sequence','delivery','--items','01.02',''))
        self.assertIn('01.03',self.words('edit','--sequence','delivery','--items','01.02',''))

    def test_also_completes_the_exact_affected_set(self):
        done_task(self.root,'01.02',no_message=True);done_task(self.root,'01.03',no_message=True)
        self.assertEqual(self.words('reopen','01.02','--reason','Review','--also',''),['01.03'])
        self.assertEqual(self.words('reopen','01.02','--reason','Review','--also','01.03',''),[])

    def test_parent_and_group_values_are_readonly_discovery(self):
        add_task(self.root,'G01.1',title='Gate')
        self.assertNotIn('G01.1',self.words('add','--parent',''))
        self.assertNotIn('02.01',self.words('add','--parent',''))
        self.assertEqual(self.words('add','--group',''),['01','90'])
        self.assertIn('G01',self.words('edit','01.02','--requires','G'))

    def test_titles_and_reasons_that_name_verbs_are_not_reparsed(self):
        self.assertEqual(self.words('add','--title','status',''),[])
        self.assertEqual(self.words('edit','01.02','--title','done','--requires','01.'),['01.01','01.03'])
        self.assertEqual(self.words('defer','01.02','--reason',''),[])

    def test_end_of_options_is_not_a_flag_lookup(self):
        self.assertEqual(self.words('status','--','--'),[])

    def test_corrupt_and_absent_projects_fail_quietly_without_writes(self):
        (self.root/'task-state.json').write_text('{broken')
        before=self.snapshot()
        for words in (['--root',str(self.root),'status',''],['--root',str(self.root/'absent'),'status','']):
            with redirect_stdout(io.StringIO()) as out,redirect_stderr(io.StringIO()) as err:
                self.assertEqual(main(words),0)
            self.assertEqual(out.getvalue(),'');self.assertEqual(err.getvalue(),'')
        self.assertEqual(self.snapshot(),before)

    def test_lookup_does_not_create_missing_lock(self):
        (self.root/'.task-state.lock').unlink()
        self.words('status','01.');self.assertFalse((self.root/'.task-state.lock').exists())

    def test_real_bash_syntax_and_identity_lookup_in_path_with_spaces(self):
        subprocess.run(['bash','-n',str(ASSET)],check=True,capture_output=True)
        self.assertEqual(self.bash('--root',str(self.root),'status','01.'),['01.01','01.02','01.03'])
        self.assertIn('--dry-run',self.bash('edit','01.02','--dr'))
        self.assertEqual(set(self.bash('')),set(COMMANDS))

    def test_real_bash_preserves_file_and_directory_candidates_with_spaces(self):
        (self.root/'message notes.md').write_text('Text')
        (self.root/'project space').mkdir()
        self.assertEqual(self.bash('done','01.02','--message-file','message '),['message notes.md'])
        self.assertEqual(self.bash('--root','project '),['project space'])
        self.assertEqual(self.bash('--root=project '),['--root=project space'])

    def test_real_helper_ignores_pythonpath_and_never_executes_descriptions(self):
        poison=self.root/'poison';poison.mkdir();(poison/'json.py').write_text('raise RuntimeError("poison")')
        marker=self.root/'MUST-NOT-EXIST'
        add_task(self.root,'03.01',title='$(touch '+str(marker)+')',description='`touch '+str(marker)+'`')
        before=self.snapshot()
        p=subprocess.run([sys.executable,'-I','-B',str(HELPER),'--root',str(self.root),'status','03.'],
                         cwd=poison,env=dict(os.environ,PYTHONPATH=str(poison)),text=True,capture_output=True,timeout=30)
        self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(p.stdout,'03.01\n');self.assertEqual(p.stderr,'')
        self.assertFalse(marker.exists());self.assertEqual(self.snapshot(),before)
        self.assertFalse((self.root/'.venv').exists())

    def test_shell_assets_only_register_the_intended_executables(self):
        p=subprocess.run(['bash','--noprofile','--norc','-c','source "$1"; complete -p queuetie ./queuetie',
                          'completion-test',str(ASSET)],text=True,capture_output=True,timeout=30)
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(len(p.stdout.splitlines()),2)
        self.assertNotIn('complete_task',ASSET.read_text())
        self.assertNotIn('eval',ASSET.read_text())


if __name__=='__main__':unittest.main()
