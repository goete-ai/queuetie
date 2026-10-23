"""Whole-generation --expected-revision for ordinary CLI mutations (45.03)."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from queuetie.api import ApiError, Project

SOURCE = Path(__file__).resolve().parents[1]
ENV = dict(os.environ, PYTHONPATH=str(SOURCE / 'src'), PYTHONDONTWRITEBYTECODE='1')

# (CLI arguments, API command, API arguments) for each reviewed mutation, applied in order.
CASES = (
    (('edit', '01.01', '--priority', '8'), 'edit_task', dict(ident='01.01', changes=dict(priority=8))),
    (('add', '01.03', '--title', 'Third'), 'add_task', dict(ident='01.03', title='Third')),
    (('note', '01.01', '-m', 'Observed.'), 'note_task', dict(ident='01.01', message='Observed.')),
    (('done', '01.01', '-m', 'Verified.'), 'done_task', dict(ident='01.01', message='Verified.')),
    (('reopen', '01.01', '--reason', 'Recheck.'), 'reopen_task', dict(ident='01.01', reason='Recheck.')),
    (('remove', '01.03'), 'remove_tasks', dict(identifiers=['01.03'])),
    (('restore', '01.03'), 'restore_task', dict(ident='01.03')),
    (('select', '01.01'), 'select', dict(ident='01.01')),
)


def files(root):
    return {str(p.relative_to(root)): (p.read_bytes(), p.stat().st_mtime_ns)
            for p in root.rglob('*') if p.is_file()}


class ReviewedRevisionTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix='qt 45.03 ')
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve() / 'project'
        self.project = Project(self.root)
        self.project.command('initialize')
        self.project.command('add_task', dict(ident='01.01', title='First'))
        self.project.command('add_task', dict(ident='01.02', title='Second'))

    def cli(self, *args, code=0):
        result = subprocess.run([sys.executable, '-m', 'queuetie', '--root', str(self.root), *args, '--json'],
                                capture_output=True, text=True, env=ENV, timeout=60)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return json.loads(result.stdout if code == 0 else result.stderr)

    def concurrent_write(self, n):
        self.cli('note', '01.02', '-m', f'Concurrent writer {n}.')

    def test_preview_stale_and_apply_match_the_api_for_each_mutation(self):
        for n, (cli_args, name, arguments) in enumerate(CASES):
            with self.subTest(command=cli_args[0]):
                before = files(self.root)
                preview = self.cli(*cli_args, '--dry-run')['data']
                api = self.project.command(name, arguments, dry_run=True)
                token = preview['generation_revision']
                self.assertEqual(token, api.revision)
                self.assertEqual(token, self.project.capture().revision)
                self.assertEqual(token, self.cli('revision')['data']['revision'])
                self.assertEqual(files(self.root), before)          # previews and cancellation write nothing
                self.concurrent_write(n)
                written = files(self.root)
                error = self.cli(*cli_args, '--expected-revision', token, code=2)['error']
                with self.assertRaises(ApiError) as caught:
                    self.project.command(name, arguments, expected_revision=token)
                self.assertEqual((error['code'], error['details']['reason']), ('conflict', 'stale_revision'))
                self.assertEqual((caught.exception.code, caught.exception.reason, caught.exception.publication),
                                 ('conflict', 'stale_revision', 'not-started'))
                self.assertEqual(error['details']['publication'], 'not-started')
                self.assertEqual(files(self.root), written)         # refused before publication
                fresh = self.cli(*cli_args, '--dry-run')['data']['generation_revision']
                self.cli(*cli_args, '--expected-revision', fresh)

    def test_multiline_content_exact_retries_and_uncertain_outcomes(self):
        message = self.root.parent / 'message.md'
        message.write_text('Line one — café.\n\n- item\n')
        token = self.cli('done', '01.01', '--message-file', str(message), '--dry-run')['data']['generation_revision']
        self.cli('done', '01.01', '--message-file', str(message), '--expected-revision', token)
        self.assertEqual(self.project.capture().status('01.01', history=True).data['history'][-1]['message'],
                         'Line one — café.\n\n- item\n')
        # After an uncertain outcome, replaying the reviewed token can never apply twice.
        before = files(self.root)
        replay = self.cli('done', '01.01', '--message-file', str(message), '--expected-revision', token, code=2)
        self.assertEqual(replay['error']['details']['reason'], 'stale_revision')
        self.assertEqual(files(self.root), before)
        # The native exact retry (without a token) stays idempotent.
        self.cli('done', '01.01', '--message-file', str(message))
        self.assertEqual(len(self.project.capture().status('01.01', history=True).data['history']), 1)
        keyed = self.cli('note', '01.02', '-m', 'Keyed.', '--request-id', 'note.1', '--dry-run')['data']['generation_revision']
        self.cli('note', '01.02', '-m', 'Keyed.', '--request-id', 'note.1', '--expected-revision', keyed)
        self.assertEqual(self.cli('note', '01.02', '-m', 'Keyed.', '--request-id', 'note.1',
                                  '--expected-revision', keyed, code=2)['error']['details']['reason'], 'stale_revision')
        self.assertTrue(self.cli('note', '01.02', '-m', 'Keyed.', '--request-id', 'note.1')['data']['already_recorded'])

    def test_sequences_and_invalid_tokens(self):
        token = self.cli('add', 'flow', '--sequence', '--title', 'Flow', '--items', '01.01', '01.02',
                         '--dry-run')['data']['generation_revision']
        self.cli('add', 'flow', '--sequence', '--title', 'Flow', '--items', '01.01', '01.02', '--expected-revision', token)
        self.assertEqual(self.project.capture().sequence_status('flow').data['items'], ['01.01', '01.02'])
        before = files(self.root)
        for value in ('abc', 'A' * 64):
            with self.subTest(value=value):
                self.assertEqual(self.cli('edit', '01.01', '--priority', '3', '--expected-revision', value,
                                          code=2)['error']['code'], 'invalid_arguments')
        self.assertEqual(files(self.root), before)
        # Without a review, ordinary commands keep their native behavior.
        self.cli('edit', '01.01', '--priority', '3')

    def test_specialized_tokens_keep_their_meaning(self):
        rejected = self.cli('add', '--title', 'Not now', '--disposition', 'rejected', '--reason', 'Out of scope.',
                            '--dry-run')['data']
        self.assertNotIn('generation_revision', rejected)
        self.cli('add', '--title', 'Not now', '--disposition', 'rejected', '--reason', 'Out of scope.',
                 '--expected-revision', rejected['revision'])
        self.project.command('add_task', dict(ident='G01.1', title='Accept'))
        create = ('add', '--milestone', 'm1', '--title', 'M1', '--items', '01.01', '01.02', '--gate', 'G01.1', '--convert-gate')
        milestone = self.cli(*create, '--dry-run')['data']
        self.assertNotIn('generation_revision', milestone)
        self.assertNotEqual(milestone['revision'], self.project.capture().revision)
        self.cli(*create, '--expected-revision', milestone['revision'])
        self.assertEqual(self.cli('edit', '01.01', '--gate', 'G01.1', code=2)['error']['code'], 'invalid_arguments')


if __name__ == '__main__':
    unittest.main()
