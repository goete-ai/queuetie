"""Pipe/file equivalence and input acquisition without blocking project writers."""
import io
import json
import os
from pathlib import Path
import subprocess
import sys
from unittest import mock
from queuetie.operations import add_task, edit_task, done_task, initialize
from queuetie.tracker import Tracker
from queuetie.errors import TaskError
from test_product import ProductCase, ROOT


class TextInputTests(ProductCase):
    def pipe(self, args, data, expected=0):
        result = subprocess.run([sys.executable, '-m', 'queuetie', *args], input=data,
             cwd=self.root, env=dict(os.environ, PYTHONPATH=str(ROOT/'src')),
             capture_output=True, timeout=30)
        self.assertEqual(result.returncode, expected, result.stdout+result.stderr)
        self.assertNotIn(b'Traceback',result.stderr)
        return result

    def test_unicode_crlf_description_matches_real_file_input(self):
        initialize(self.root)
        text='First café\r\nSecond 雪\r\n'
        source=self.root/'description.md';source.write_bytes(text.encode())
        self.pipe(['add','--title','Piped','--description-file','-'],text.encode())
        self.cli('add','--title','File','--description-file',str(source))
        tracker=Tracker(self.root)
        self.assertEqual(tracker.tasks['01.01'].description,tracker.tasks['01.02'].description)
        self.assertIn('First café\nSecond 雪',tracker.tasks['01.01'].description)
        self.cli('check','--generated')

    def test_message_pipe_preserves_internal_crlf_and_exact_retries(self):
        self.setup_tasks()
        text='Evidence café\r\nSecond 雪\r\n'.encode()
        self.pipe(['done','01.01','--message-file','-'],text)
        once=self.files()
        self.pipe(['done','01.01','--message-file','-'],text)
        self.assertEqual(once,self.files())
        history=json.loads(self.cli('status','01.01','--history','--json').stdout)['data']
        self.assertIn('Evidence café\r\nSecond 雪',json.dumps(history,ensure_ascii=False).replace('\\r','\r').replace('\\n','\n'))
        self.assertIn(b'Evidence caf\xc3\xa9\r\nSecond', (self.root/'DONE.md').read_bytes())
        self.cli('check','--generated','--strict-evidence')

    def test_empty_description_clears_but_empty_message_refuses(self):
        self.setup_tasks()
        self.pipe(['edit','01.01','--description-file','-'],b'')
        self.assertEqual(Tracker(self.root).tasks['01.01'].description,'')
        for text in (b'',b' \r\n\t'):
            before=self.files()
            self.pipe(['done','01.01','--message-file','-'],text,expected=2)
            self.assertEqual(before,self.files())
        self.pipe(['add','--title','Empty description','--description-file','-'],b'')
        self.assertEqual(Tracker(self.root).tasks['01.03'].description,'')

    def test_invalid_utf8_nul_and_reserved_text_do_not_publish(self):
        self.setup_tasks()
        cases=[(['edit','01.01','--description-file','-'],v) for v in
               (b'\xff',b'invalid\0text',b'<!-- task: {} -->')]
        cases += [(['done','01.01','--message-file','-'],v) for v in
                  (b'\xff',b'bad\0message',b'<!-- task-completion: injected -->')]
        for args,text in cases:
            with self.subTest(args=args,text=text):
                before=self.files()
                self.pipe(args,text,expected=2)
                self.assertEqual(before,self.files())

    def test_fenced_structure_remains_literal_text(self):
        initialize(self.root)
        text=b'```md\n<!-- task: {} -->\n```\n'
        self.pipe(['add','--title','Example','--description-file','-'],text)
        self.assertIn('<!-- task: {} -->',Tracker(self.root).tasks['01.01'].description)
        self.pipe(['done','01.01','--message-file','-'],b'```md\n<!-- task-completion: demo -->\n```\n')
        self.cli('check','--generated','--strict-evidence')

    def test_literal_dash_and_option_like_paths_remain_files(self):
        self.setup_tasks()
        (self.root/'-').write_text('Literal dash file.\n')
        (self.root/'--message').write_text('Looks like an option.\n')
        self.pipe(['edit','01.01','--description-file','./-'],b'STDIN must be ignored')
        self.assertEqual(Tracker(self.root).tasks['01.01'].description,'Literal dash file.')
        self.pipe(['done','01.01','--message-file','./--message'],b'not the message')
        self.assertIn('Looks like an option.',(self.root/'DONE.md').read_text())
        with mock.patch('sys.stdin',io.StringIO('wrong')):
            edit_task(self.root,'01.02',description_file=self.root/'-')
        self.assertEqual(Tracker(self.root).tasks['01.02'].description,'Literal dash file.')

    def test_sequence_descriptions_also_accept_stdin(self):
        self.cli('init')
        self.pipe(['add','--sequence','work','--title','Work','--description-file','-'],b'Capture notes.')
        self.pipe(['edit','--sequence','work','--description-file','-'],b'Revised notes.')
        self.assertEqual(Tracker(self.root).sequences['work'].description,'Revised notes.')

    def test_conflicting_inputs_are_rejected_before_reading_stdin(self):
        self.setup_tasks()
        from queuetie.cli import main
        stream=mock.Mock(); stream.buffer=stream
        with mock.patch('sys.stdin',stream), mock.patch('sys.stderr',io.StringIO()):
            for args in (['done','01.01','--message-file','-','--no-message'],
                         ['add','--title','No','--description-file','-','--description','conflict']):
                with self.assertRaises(SystemExit): main(args)
        stream.read.assert_not_called()

    def test_broken_input_stream_leaves_project_unchanged(self):
        initialize(self.root)
        stream=mock.Mock();stream.buffer=stream;stream.read.side_effect=BrokenPipeError('broken source')
        before=self.files()
        with mock.patch('sys.stdin',stream),self.assertRaisesRegex(TaskError,'stdin.*broken source'):
            add_task(self.root,title='Must not appear',description_file='-')
        self.assertEqual(before,self.files())
        stream.read.assert_called_once()

    def test_programmatic_stdin_is_read_once_and_configuration_changes_refuse(self):
        self.setup_tasks()
        cfg=self.root/'queuetie.toml'
        stream=mock.Mock();stream.buffer=stream
        def read():
            cfg.write_text(cfg.read_text()+'\n# changed during acquisition\n')
            return b'Captured once.'
        stream.read.side_effect=read
        before=Tracker(self.root).tasks['01.01'].description
        with mock.patch('sys.stdin',stream),self.assertRaisesRegex(TaskError,'configuration changed'):
            edit_task(self.root,'01.01',description_file='-')
        stream.read.assert_called_once()
        self.assertEqual(Tracker(self.root).tasks['01.01'].description,before)

    def test_managed_hardlink_and_symlink_inputs_still_refuse(self):
        self.setup_tasks()
        alias=self.root/'alias.md';alias.symlink_to(self.root/'DONE.md')
        hard=self.root/'hard.md';os.link(self.root/'TASKS.md',hard)
        for path in (alias,hard):
            with self.subTest(path=path):
                before=self.files()
                with self.assertRaisesRegex(TaskError,'separate'):
                    edit_task(self.root,'01.01',description_file=path)
                self.assertEqual(before,self.files())

    def test_slow_pipe_allows_concurrent_writer_then_publishes_latest_snapshot(self):
        self.setup_tasks()
        code='''
import os, sys
from queuetie.cli import main
class Input:
    @property
    def buffer(self): return self
    def read(self):
        os.write(2, b'READING\\n')
        return sys.__stdin__.buffer.read()
sys.stdin=Input()
raise SystemExit(main(['done','01.01','--message-file','-']))
'''
        child=subprocess.Popen([sys.executable,'-c',code],cwd=self.root,
            env=dict(os.environ,PYTHONPATH=str(ROOT/'src')),stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        try:
            import selectors
            with selectors.DefaultSelector() as selector:
                selector.register(child.stderr, selectors.EVENT_READ)
                self.assertTrue(selector.select(15),'reader did not reach pipe')
            self.assertEqual(child.stderr.readline(),b'READING\n')
            self.cli('done','01.02','-m','Independent writer finished while pipe open.')
            out,err=child.communicate(b'Piped completion.\n',timeout=30)
            self.assertEqual(child.returncode,0,out+err)
        finally:
            if child.poll() is None: child.kill()
            child.communicate()
        self.assertEqual(Tracker(self.root).done,{'01.01','01.02'})
        self.cli('check','--generated','--strict-evidence')

    def test_real_file_read_does_not_hold_project_writer_lock(self):
        self.setup_tasks()
        from queuetie.text_input import read_text_file
        path=self.root/'message.md';path.write_text('Outer message.\n')
        def read(*args):
            self.cli('edit','01.02','--priority','3')
            return read_text_file(*args)
        with mock.patch('queuetie.text_input.read_text_file',side_effect=read):
            done_task(self.root,'01.01',message_file=path)
        self.assertEqual(Tracker(self.root).tasks['01.02'].metadata['priority'],3)


    def test_unavailable_or_closed_programmatic_stdin_is_clean_error(self):
        initialize(self.root)
        closed=io.StringIO('already closed');closed.close()
        for stream in (None,closed):
            with self.subTest(stream=stream):
                before=self.files()
                with mock.patch('sys.stdin',stream),self.assertRaisesRegex(TaskError,'stdin'):
                    add_task(self.root,title='Must not publish',description_file='-')
                self.assertEqual(before,self.files())

    def test_cli_with_closed_fd_zero_reports_error_without_traceback(self):
        initialize(self.root);before=self.files()
        result=subprocess.run(['bash','-c','exec 0<&-; exec "$@"','closed-stdin',
              sys.executable,'-m','queuetie','add','--title','Not created','--description-file','-'],
              cwd=self.root,env=dict(os.environ,PYTHONPATH=str(ROOT/'src')),
              capture_output=True,text=True,timeout=30)
        self.assertEqual(result.returncode,2,result.stdout+result.stderr)
        self.assertIn('stdin is unavailable',result.stderr)
        self.assertNotIn('Traceback',result.stderr)
        self.assertEqual(before,self.files())
