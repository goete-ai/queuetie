"""26.02 bounded input, complete JSON/human output, and safe shell completion."""
from contextlib import contextmanager
import io
import json
import os
from pathlib import Path
import subprocess
import sys
from unittest import mock

from queuetie.commitments import disposition_tasks
from queuetie.errors import TaskError
from queuetie.operations import add_task, change_state
from queuetie.sequence_ops import change_sequence
from queuetie.shell_completion import suggest
from queuetie.text_input import CAPTURE_REASON_MAX_BYTES, acquire_text
from queuetie.tracker import Tracker
from disposition_storage_support import managed, forbid_providers
from unplanned_commitment_support import CommitmentCase, invoke
from test_product import ROOT


class UnplannedCommitmentInputTests(CommitmentCase):
    def test_readme_public_vocabulary_and_count_match_the_actual_parser(self):
        import re
        from queuetie.cli import COMMANDS
        root = Path(__file__).resolve().parents[1]
        self.assertIn('(docs/USAGE.md)', (root / 'README.md').read_text(encoding='utf-8'))
        text = (root / 'docs/USAGE.md').read_text(encoding='utf-8')
        section = text.split('## One canonical verb per responsibility\n', 1)[1].split('### ', 1)[0]
        verbs = re.findall(r'^\| `([a-z]+)(?:[^`]*?)` \|', section, re.MULTILINE)
        self.assertCountEqual(verbs, list(COMMANDS))
        self.assertEqual(len(verbs), len(set(verbs)))
        self.assertIn(f'There are **{len(COMMANDS)} public verbs and no command aliases**', section)


    def test_contradictory_syntax_refuses_before_any_reason_input_editor_or_provider(self):
        cases = [[], ['idea'], ['idea','--to','planned','--at-start'],
                 ['idea','--to','planned','--in-sequence','work'],
                 ['idea','--to','planned','--group-only','--in-sequence','work','--at-start'],
                 ['idea','--to','planned','--in-sequence','work','--at-start','--at-end'],
                 ['idea','--to','unplanned','--group-only'],
                 ['idea','--to','unplanned','--in-sequence','work','--at-start'],
                 ['idea','--to','unplanned','--to','planned'],
                 ['idea','--to','planned','--group-only','--group-only'],
                 ['idea','--to','unplanned','--expected-revision','bad'],
                 ['idea','--to','unplanned','--reason','Two sources'],
                 ['idea','--to','unplanned','--editor'],
                 ['idea','--to','rejected','--group-only'],
                 ['idea','--to','planned','--in-sequence','Bad Name','--at-start']]
        before = managed(self.root)
        for words in cases:
            with self.subTest(words=words), forbid_providers(), \
                 mock.patch('queuetie.commitments.acquire_text',side_effect=AssertionError('input read')), \
                 mock.patch('queuetie.authoring.prepare_editor',side_effect=AssertionError('editor launched')):
                result = self.change(*words,'--reason-file','-',expected=2)
                self.assertEqual(result['code'],'invalid_arguments')
                self.assertEqual(managed(self.root),before)

    def test_missing_blank_nul_and_surrogate_reasons_never_publish(self):
        self.refused('idea','--to','unplanned',code='invalid_arguments')
        for reason in ('', ' \t\r\n ', 'reason\0text', '\ud800'):
            with self.subTest(reason=repr(reason)):
                self.refused('idea','--to','unplanned','--reason',reason,code='invalid_arguments')
        self.refused('idea','--to','unplanned','--reason-file','-',stdin=io.BytesIO(b'\n  \n'))

    def test_utf8_reason_limit_applies_to_inline_file_and_stdin(self):
        exact = '雪' * (CAPTURE_REASON_MAX_BYTES // 3) + 'x' * (CAPTURE_REASON_MAX_BYTES % 3)
        path = self.root/'reason.txt'
        before = managed(self.root)
        for over in (False,True):
            text = exact + ('x' if over else '')
            path.write_bytes(text.encode())
            for words, stream in ((['--reason',text],None),(['--reason-file',str(path)],None),
                                  (['--reason-file','-'],io.BytesIO(text.encode()))):
                with self.subTest(over=over,source=words[0]):
                    result = self.change('idea','--to','unplanned',*words,'--dry-run',
                                         expected=2 if over else 0,stdin=stream)
                    if not over:
                        self.assertEqual(result['reason'],exact)
                        self.assertTrue(result['can_apply'])
                    else:
                        self.assertIn(str(CAPTURE_REASON_MAX_BYTES),result['message'])
                    self.assertEqual(managed(self.root),before)

    def test_short_read_stdin_is_captured_through_eof_without_closing_or_reopening(self):
        class ShortReads(io.BytesIO):
            def __init__(self,raw): super().__init__(raw); self.reads=[]
            def read(self,size=-1): self.reads.append(size); return super().read(min(size,3))
        raw = '  Exact café\r\nsecond line\rstill exact\n '.encode()
        stream = ShortReads(raw)
        with forbid_providers(), mock.patch('queuetie.disposition_operations.state_lock',wraps=__import__(
                'queuetie.storage',fromlist=['state_lock']).state_lock) as lock:
            report = self.change('idea','--to','unplanned','--reason-file','-',stdin=stream)
        self.assertEqual(report['reason'],raw.decode().strip())
        self.assertEqual(stream.tell(),len(raw))
        self.assertFalse(stream.closed)
        self.assertTrue(all(0 < amount <= CAPTURE_REASON_MAX_BYTES+1 for amount in stream.reads))
        self.assertEqual(lock.call_count,1)
        self.strict()

    def test_reason_files_refuse_output_aliases_invalid_utf8_devices_and_missing_paths(self):
        tracker = Tracker(self.root)
        symlink, hardlink = self.root/'symlink', self.root/'hardlink'
        symlink.symlink_to(tracker.config.tasks)
        os.link(tracker.config.tasks,hardlink)
        invalid = self.root/'invalid.txt'; invalid.write_bytes(b'\xff')
        nul = self.root/'nul.txt'; nul.write_bytes(b'Text\0')
        fifo = self.root/'fifo'; os.mkfifo(fifo)
        for path in [tracker.config.tasks,tracker.config.state,tracker.config.done,tracker.config.todo,
                     tracker.config.config_file,self.root/'.task-state.lock',symlink,hardlink,invalid,nul,
                     fifo,self.root,self.root/'missing',Path('/dev/null')]:
            with self.subTest(path=path):
                self.refused('idea','--to','unplanned','--reason-file',path)

    def test_literal_dash_path_and_stdin_have_distinct_meanings(self):
        dash = self.root/'-'; dash.write_text('File reason')
        with mock.patch('sys.stdin',io.BytesIO(b'Stdin reason')):
            _, report = disposition_tasks(self.root,['idea'],'unplanned',reason_file=dash,dry_run=True)
        self.assertEqual(report['reason'],'File reason')
        report = self.change('idea','--to','unplanned','--reason-file','-',stdin=io.BytesIO(b'Stdin reason'))
        self.assertEqual(report['reason'],'Stdin reason')

    def test_changed_configuration_during_input_is_refused_without_overwriting_it(self):
        path=self.root/'reason.txt';path.write_text('Review')
        config=Tracker(self.root).config.config_file
        captured={}
        def changed(*args,**kwargs):
            value=acquire_text(*args,**kwargs)
            config.write_bytes(config.read_bytes()+b'\n# Independent configuration edit\n')
            captured['files']=managed(self.root)
            return value
        with mock.patch('queuetie.commitments.acquire_text',side_effect=changed):
            self.change('idea','--to','unplanned','--reason-file',path,expected=2)
        self.assertEqual(managed(self.root),captured['files'])

    def test_input_rebound_to_output_between_capture_and_writer_is_refused(self):
        from queuetie.storage import state_lock
        path=self.root/'reason.txt';path.write_text('Review')
        original=managed(self.root)
        @contextmanager
        def rebound(root):
            path.unlink(); path.symlink_to(Tracker(self.root).config.tasks)
            with state_lock(root): yield
        with mock.patch('queuetie.disposition_operations.state_lock',side_effect=rebound):
            self.change('idea','--to','unplanned','--reason-file',path,expected=2)
        self.assertEqual(managed(self.root),original)

    def test_preview_without_lockfile_and_noop_never_create_a_writer_lock(self):
        lock=self.root/'.task-state.lock';lock.unlink(missing_ok=True)
        before=self.files()
        with mock.patch('queuetie.disposition_operations.state_lock',side_effect=AssertionError('writer lock')):
            self.change('idea','--to','unplanned','--reason','Preview','--dry-run')
            self.change('idea','--to','planned')
        self.assertEqual(self.files(),before)
        self.assertFalse(lock.exists())

    def test_completion_vocabulary_is_static_and_dynamic_candidates_never_grant_consent(self):
        with forbid_providers(), mock.patch('queuetie.shell_completion.Tracker',side_effect=AssertionError('project read')):
            self.assertEqual(suggest(['disposition','idea','--to','']),['planned','unplanned','rejected'])
            self.assertEqual(suggest(['disposition','idea','--to=u']),['--to=unplanned'])
            self.assertEqual(suggest(['disposition','idea','--to','unplanned','--in-s']),[])
            self.assertEqual(suggest(['disposition','idea','--group-only','--at-']),[])
            self.assertEqual(suggest(['disposition','idea','--reason','text','--reason-f']),[])
            self.assertIn('--expected-revision',suggest(['disposition','--ex']))
        add_task(self.root,'G01.1',title='Acceptance')
        add_task(self.root,'02.01',title='Anchor')
        change_sequence(self.root,'add','delivery',title='Delivery',items=['02.01'])
        change_state(self.root,'select',ident='idea')
        prefix=['--root',str(self.root),'disposition']
        before=managed(self.root)
        with forbid_providers():
            self.assertEqual(suggest(prefix+['']),['01.01','02.01'])
            self.assertEqual(suggest(prefix+['idea','--also','']),['02.01'])
            self.assertEqual(suggest(prefix+['idea','--clear-selection','']),['01.01'])
            self.assertEqual(suggest(prefix+['idea','--acknowledge-gate','']),['G01.1'])
            self.assertEqual(suggest(prefix+['idea','--in-sequence','']),['delivery'])
            self.assertEqual(suggest(prefix+['idea','--in-sequence','delivery','--before-item','']),['02.01'])
        self.assertEqual(managed(self.root),before)

    def test_bash_reason_file_completion_handles_spaces_and_equals_without_publication(self):
        (self.root/'reason with spaces.txt').write_text('Review')
        script='source "$1"; shift; COMP_WORDS=("$@"); COMP_CWORD=$((${#COMP_WORDS[@]}-1)); _queuetie_complete; printf "%s\\0" "${COMPREPLY[@]}"'
        before=self.files()
        for words in (['--reason-file','reason'],['--reason-file=reason']):
            result=subprocess.run(['bash','--noprofile','--norc','-c',script,'completion',
                str(ROOT/'src/queuetie/shell/queuetie.bash'),'queuetie','disposition','idea','--to','unplanned',*words],
                cwd=self.root,env=dict(os.environ,QUEUETIE_COMPLETION_PYTHON=sys.executable),capture_output=True,timeout=20)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual(result.stderr,b'')
            prefix='' if len(words)==2 else '--reason-file='
            self.assertIn((prefix+'reason with spaces.txt').encode(),result.stdout.split(b'\0'))
        self.assertEqual(self.files(),before)
