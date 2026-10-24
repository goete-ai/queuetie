"""Native select/defer/undefer previews and reviewed application (45.02)."""
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

from queuetie.api import ApiError, Project

SOURCE = Path(__file__).resolve().parents[1]
ENV = dict(os.environ, PYTHONPATH=str(SOURCE / 'src'), PYTHONDONTWRITEBYTECODE='1')
GIT = dict(ENV, GIT_AUTHOR_NAME='T', GIT_AUTHOR_EMAIL='t@example.com',
           GIT_COMMITTER_NAME='T', GIT_COMMITTER_EMAIL='t@example.com')


def files(root):
    return {str(p.relative_to(root)): (p.read_bytes(), p.stat().st_mtime_ns)
            for p in root.rglob('*') if p.is_file() and '.git' not in p.parts}


class StatePreviewTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix='qt 45.02 ')
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve() / 'project'
        self.project = Project(self.root)
        self.project.command('initialize')
        self.project.command('add_task', dict(ident='01.01', title='First'))
        self.project.command('add_task', dict(ident='01.02', title='Second', requires=['01.01']))
        self.project.command('add_task', dict(ident='01.03', title='Third'))

    def cli(self, *args, code=0):
        result = subprocess.run([sys.executable, '-m', 'queuetie', '--root', str(self.root), *args, '--json'],
                                capture_output=True, text=True, env=ENV, timeout=60)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return json.loads(result.stdout if code == 0 else result.stderr)

    def git(self, *args):
        subprocess.run(['git', *args], cwd=self.root, env=GIT, check=True, capture_output=True)

    def test_previews_write_nothing_create_no_lock_and_match_the_cli(self):
        (self.root / '.task-state.lock').unlink()
        before = files(self.root)
        for cli_args, name, arguments in (
                (('select', '01.03', '--reason', 'Shorter first.'), 'select', dict(ident='01.03', reason='Shorter first.')),
                (('defer', '01.01', '--reason', 'Later.'), 'defer', dict(ident='01.01', reason='Later.'))):
            with self.subTest(name=name):
                api = self.project.command(name, arguments, dry_run=True)
                cli = self.cli(*cli_args, '--dry-run')['data']
                self.assertEqual(api.data, cli)
                self.assertEqual((api.publication, api.changed), ('not-started', True))
                self.assertEqual(api.revision, cli['revision'])
                self.assertEqual(cli['revision'], self.project.capture().revision)
                self.assertTrue(cli['dry_run'])
        self.assertEqual(files(self.root), before)
        self.assertFalse((self.root / '.task-state.lock').exists())

    def test_selection_preview_cancel_apply_and_stale(self):
        preview = self.cli('select', '01.03', '--reason', 'Shorter first.', '--dry-run')['data']
        self.assertEqual(preview['selection'], {'before': None, 'after': {'task': '01.03', 'reason': 'Shorter first.', 'at_commit': None}})
        self.assertEqual(preview['eligibility_changes'], [{'task': '01.03', 'before': 'ready', 'after': 'active'}])
        self.assertEqual(preview['recommendations']['after']['next'], ['01.03'])
        # Cancelling is not applying: nothing to undo.
        self.assertIsNone(self.project.capture().status('01.03').data['active'] or None)
        applied = self.cli('select', '01.03', '--reason', 'Shorter first.', '--expected-revision', preview['revision'])['data']
        self.assertEqual(applied['current'], preview['selection']['after'])
        # Clearing has its own preview, bound to the new generation.
        clear = self.project.command('select', dict(clear=True), dry_run=True)
        self.assertEqual(clear.data['selection']['after'], None)
        self.project.command('note_task', dict(ident='01.01', message='Concurrent observation.'))
        before = files(self.root)
        with self.assertRaises(ApiError) as caught:
            self.project.command('select', dict(clear=True), expected_revision=clear.revision)
        self.assertEqual((caught.exception.reason, caught.exception.publication), ('stale_revision', 'not-started'))
        error = self.cli('select', '--clear', '--expected-revision', clear.revision, code=2)['error']
        self.assertEqual((error['code'], error['details']['reason']), ('conflict', 'stale_revision'))
        self.assertEqual(files(self.root), before)

    def test_date_and_commit_waits_and_time_assumptions(self):
        tomorrow = (datetime.now(timezone.utc).date() + timedelta(days=1)).isoformat()
        preview = self.cli('defer', '01.01', '--reason', 'Wait a day.', '--until', tomorrow, '--dry-run')['data']
        self.assertEqual((preview['deferral']['before'], preview['deferral']['after']['mode'],
                          preview['deferral']['after']['until'], preview['deferral']['after']['remaining_days']),
                         (None, 'date', tomorrow, 1))
        self.assertEqual(preview['recommendations']['before']['next'], ['01.01'])
        self.assertEqual(preview['recommendations']['after']['next'], ['01.03'])
        # A new UTC day between review and apply refuses the reviewed token.
        later = datetime.now(timezone.utc).date() + timedelta(days=1)
        with mock.patch('queuetie.clock.today_utc', return_value=later), self.assertRaises(ApiError) as caught:
            self.project.command('defer', dict(ident='01.01', reason='Wait a day.', until=tomorrow),
                                 expected_revision=preview['revision'])
        self.assertEqual(caught.exception.reason, 'stale_revision')
        self.cli('defer', '01.01', '--reason', 'Wait a day.', '--until', tomorrow, '--expected-revision', preview['revision'])
        undefer = self.cli('undefer', '01.01', '--dry-run')['data']
        self.assertEqual((undefer['deferral']['before']['state'], undefer['deferral']['after']), ('deferred', None))
        self.cli('undefer', '01.01', '--expected-revision', undefer['revision'])

        for args in (('init', '-q'), ('add', '-A'), ('commit', '-qm', 'one')):
            self.git(*args)
        commits = self.cli('defer', '01.03', '--reason', 'Two commits.', '--for-commits', '2', '--dry-run')['data']
        self.assertEqual((commits['deferral']['after']['mode'], commits['deferral']['after']['remaining_commits']),
                         ('commits', 2))
        self.git('commit', '-q', '--allow-empty', '-m', 'two')
        self.assertEqual(self.cli('defer', '01.03', '--reason', 'Two commits.', '--for-commits', '2',
                                  '--expected-revision', commits['revision'], code=2)['error']['details']['reason'],
                         'stale_revision')

    def test_native_refusals_and_claims_are_unchanged_in_previews(self):
        before = files(self.root)
        for cli_args, name, arguments, code in (
                (('select', '01.02', '--reason', 'Blocked.'), 'select', dict(ident='01.02', reason='Blocked.'), 'unmet_prerequisites'),
                (('undefer', '01.01'), 'undefer', dict(ident='01.01'), None)):
            with self.subTest(name=name):
                applied = self.cli(*cli_args, code=2)['error']
                previewed = self.cli(*cli_args, '--dry-run', code=2)['error']
                self.assertEqual((previewed['code'], previewed['message']), (applied['code'], applied['message']))
                with self.assertRaises(ApiError) as caught:
                    self.project.command(name, arguments, dry_run=True)
                self.assertEqual((caught.exception.code, str(caught.exception)), (applied['code'], applied['message']))
                if code:
                    self.assertEqual(applied['code'], code)
        self.assertEqual(files(self.root), before)
        # Long enough for the refusal below to run while the lease is live, even under load.
        self.project.command('claim_task', dict(ident='01.03', claimant='agent.alpha', lease='20s', request_id='c.1'))
        refused = self.cli('select', '01.03', '--reason', 'Mine.', '--claimant', 'agent.beta', '--dry-run', code=2)['error']
        self.assertEqual(refused['details']['reason'], 'claimed_by_other')
        preview = self.project.command('select', dict(ident='01.03', reason='Mine.', claimant='agent.alpha'), dry_run=True)
        later = datetime.now(timezone.utc).replace(microsecond=0) + timedelta(seconds=30)
        with mock.patch('queuetie.clock.now_utc', return_value=later), self.assertRaises(ApiError) as caught:
            # The lease expires between review and apply.
            self.project.command('select', dict(ident='01.03', reason='Mine.', claimant='agent.alpha'),
                                 expected_revision=preview.revision)
        self.assertEqual(caught.exception.reason, 'stale_revision')
        for name, arguments in (('sync', {}),):
            with self.assertRaises(ApiError) as caught:
                self.project.command(name, arguments, dry_run=True)
            self.assertEqual(caught.exception.code, 'invalid_arguments')


if __name__ == '__main__':
    unittest.main()
