"""Actual Tab-key regression coverage, not only synthetic COMP_WORDS arrays."""
from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import pty
import select
import shlex
import subprocess
import sys
import time
import unittest

from queuetie.shell_words import readline_context
from queuetie.shell_completion import main as completion_main
from test_model_presentation_completion import PresentationCase, ASSET

BREAKS = ' \t\n"\'@><=;|&(:'


class ReadlineContextTests(unittest.TestCase):
    def context(self,line,point=None):
        return readline_context(str(len(line.encode()) if point is None else point),line,BREAKS)

    def test_equals_and_candidate_colons_keep_replacement_prefix(self):
        self.assertEqual(self.context('queuetie model describe --provider=alp'),
            ('--provider=',['queuetie','model','describe','--provider=alp']))
        self.assertEqual(self.context('queuetie model describe --candidate file:abc'),
            ('file:',['queuetie','model','describe','--candidate','file:abc']))
        self.assertEqual(self.context('queuetie model describe --candidate=file:abc'),
            ('--candidate=file:',['queuetie','model','describe','--candidate=file:abc']))
        self.assertEqual(self.context('queuetie model describe --provider=')[0],'--provider=')

    def test_separated_equals_and_colons_are_not_joined(self):
        self.assertEqual(self.context('queuetie model describe --spec : --provider alp'),
            ('',['queuetie','model','describe','--spec',':','--provider','alp']))
        self.assertEqual(self.context('queuetie model describe --provider = alp')[1][-3:],['--provider','=','alp'])

    def test_quotes_spaces_empty_values_and_escaped_characters(self):
        self.assertEqual(self.context('queuetie --root="/tmp/a b" model describe --spec "" --provider=alp')[1],
            ['queuetie','--root=/tmp/a b','model','describe','--spec','','--provider=alp'])
        self.assertEqual(self.context("queuetie model describe --spec-file='spec with sp"),
            ('--spec-file=',['queuetie','model','describe','--spec-file=spec with sp']))
        self.assertEqual(self.context(r'queuetie model describe --spec-file spec\ with\ sp')[1][-1],'spec with sp')
        self.assertEqual(self.context(r'queuetie model describe --spec "a\qb\"c" ')[1][-2:],['a\\qb"c',''])

    def test_cursor_is_utf8_bytes_and_ignores_suffix_after_cursor(self):
        line='queuetie --root="/tmp/café" model describe --provider=alp';point=len(line.encode())
        self.assertEqual(self.context(line+'ignored',point),self.context(line))
        for point in (-1,len(line.encode())+1,line.encode().index(b'\xc3')+1):
            with self.assertRaises((ValueError,UnicodeError)):self.context(line,point)

    def test_quoted_substitutions_remain_literal_and_are_never_executed(self):
        text='queuetie model describe --spec "$(touch NEVER); `bad` $SECRET" --provider=alp'
        self.assertEqual(self.context(text)[1][-2],'$(touch NEVER); `bad` $SECRET')
        self.assertEqual(self.context('queuetie model describe --spec "a\nb" --provider alp')[1][-3],'a\nb')
        with self.assertRaises(ValueError):self.context('queuetie $(touch NEVER) --provider alp')
        with self.assertRaises(ValueError):self.context('queuetie status # comment')

    def test_context_transport_is_nul_framed_and_invalid_input_is_quiet(self):
        line='queuetie model describe --spec "a\nb" --provider=alp'
        with redirect_stdout(io.StringIO()) as out:
            self.assertEqual(completion_main(['--readline-context',str(len(line.encode())),line,BREAKS]),0)
        prefix,words=self.context(line)
        self.assertEqual(out.getvalue(),'\0'.join([prefix,*words])+'\0')
        for args in [[],['bad',line,BREAKS],['-1',line,BREAKS],['1','\0',BREAKS]]:
            with redirect_stdout(io.StringIO()) as out:
                self.assertEqual(completion_main(['--readline-context',*args]),0)
            self.assertEqual(out.getvalue(),'')


class ReadlineBashTests(PresentationCase):
    def setUp(self):
        super().setUp()
        self.ready=self.base/'bash-ready';self.completed=self.base/'bash-completed';self.result=self.base/'bash-result'
        master,slave=pty.openpty();self.master=master
        env=dict(os.environ,PS1='',PS2='',TERM='dumb',INPUTRC='/dev/null',QUEUETIE_COMPLETION_PYTHON=sys.executable)
        env.pop('BASH_ENV',None);env.pop('ENV',None)
        self.process=subprocess.Popen(['bash','--noprofile','--norc','-i'],cwd=self.root,env=env,
            stdin=slave,stdout=slave,stderr=slave)
        os.close(slave);self.transcript=bytearray();self.addCleanup(self.close_shell)
        setup=(f'source {shlex.quote(str(ASSET))}; bind "set editing-mode emacs"; bind "set bell-style none"; '
               f'_qt_capture() {{ _queuetie_complete; printf done > {shlex.quote(str(self.completed))}; }}; '
               f'complete -o filenames -F _qt_capture queuetie; printf ready > {shlex.quote(str(self.ready))}\n')
        os.write(master,setup.encode());self.until(lambda:self.ready.exists())

    def close_shell(self):
        if self.process.poll() is None:
            try:
                os.write(self.master,b'\x15exit\n');self.process.wait(timeout=2)
            except (OSError,subprocess.TimeoutExpired):
                self.process.kill();self.process.wait(timeout=2)
        os.close(self.master)

    def until(self,predicate):
        end=time.monotonic()+15
        while not predicate():
            if time.monotonic()>end or self.process.poll() is not None:
                self.fail('Bash completion did not finish: '+self.transcript.decode(errors='replace'))
            if select.select([self.master],[],[],.02)[0]:
                try:self.transcript.extend(os.read(self.master,65536))
                except OSError:pass

    def tab(self,line):
        """Let Readline insert a real Tab result, then print the resulting argv.

        Test lines contain only known literal arguments: prepend printf rather
        than execute a queuetie operation. No eval, provider command or generated
        candidate is executed. Its parsed argument must match exactly once.
        """
        self.completed.unlink(missing_ok=True);self.result.unlink(missing_ok=True)
        os.write(self.master,(line+'\t').encode());self.until(lambda:self.completed.exists())
        os.write(self.master,b'\x01'+b"printf '%s\\0' "+b'\x05'+(' > '+shlex.quote(str(self.result))+'\n').encode())
        self.until(lambda:self.result.exists() and self.result.read_bytes().endswith(b'\0'))
        self.assertFalse(self.sentinel.exists())
        return self.result.read_bytes().decode().split('\0')[:-1]

    def command(self,*parts):
        return 'queuetie --root='+shlex.quote(str(self.root))+' '+ ' '.join(parts)

    def test_real_tab_provider_equals_and_quoted_root(self):
        result=self.tab(self.command('model','describe','--provider=alp'))
        self.assertEqual(result,['queuetie','--root='+str(self.root),'model','describe','--provider=alpha'])

    def test_real_tab_candidate_colon_and_equals_are_not_duplicated(self):
        candidate=self.words('model','describe','--provider','alpha','--candidate','')[0]
        for spec in ['--candidate '+candidate[:15],'--candidate='+candidate[:15]]:
            result=self.tab(self.command('model','describe','--provider=alpha',spec))
            self.assertEqual(result[-1],candidate if spec.startswith('--candidate ') else '--candidate='+candidate)

    def test_real_tab_keeps_literal_colon_argument_and_static_flags(self):
        result=self.tab(self.command('model','describe','--spec',':','--provider=alp'))
        self.assertEqual(result[-3:],['--spec',':','--provider=alpha'])
        result=self.tab(self.command('model','describe','--spec-f'))
        self.assertEqual(result[-1],'--spec-file')

    def test_real_tab_file_spaces_escaped_colon_and_quoted_equals(self):
        (self.root/'spec with spaces.txt').write_text('raw')
        (self.root/'colon:sample.txt').write_text('raw')
        result=self.tab(self.command('model','describe','--spec-file=spec\\ w'))
        self.assertEqual(result[-1],'--spec-file=spec with spaces.txt')
        result=self.tab(self.command('model','describe','--spec-file="spec w'))
        self.assertEqual(result[-1],'--spec-file=spec with spaces.txt')
        result=self.tab(self.command('model','describe','--spec-file','colon:sa'))
        self.assertEqual(result[-1],'colon:sample.txt')


if __name__=='__main__':unittest.main()
