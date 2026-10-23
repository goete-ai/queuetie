"""Opt-in claim-aware select/defer/undefer/done admission (45.04)."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

from queuetie.api import ApiError, Project

SOURCE = Path(__file__).resolve().parents[1]
ENV = dict(os.environ, PYTHONPATH=str(SOURCE / 'src'), PYTHONDONTWRITEBYTECODE='1')

ACTIONS = (  # (CLI arguments, API command, API arguments)
    (('select', '01.01'), 'select', dict(ident='01.01')),
    (('defer', '01.01', '--reason', 'Later.'), 'defer', dict(ident='01.01', reason='Later.')),
    (('done', '01.01', '-m', 'Verified.'), 'done_task', dict(ident='01.01', message='Verified.')),
)


def files(root):
    return {str(p.relative_to(root)): (p.read_bytes(), p.stat().st_mtime_ns)
            for p in root.rglob('*') if p.is_file() and p.name != '.task-state.lock'}


class ClaimAdmissionTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix='qt 45.04 ')
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve() / 'project'
        self.project = Project(self.root)
        self.project.command('initialize')
        self.project.command('add_task', dict(ident='01.01', title='First'))
        self.project.command('add_task', dict(ident='01.02', title='Second', requires=['01.01']))

    def cli(self, *args, code=0):
        result = subprocess.run([sys.executable, '-m', 'queuetie', '--root', str(self.root), *args, '--json'],
                                capture_output=True, text=True, env=ENV, timeout=60)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return json.loads(result.stdout if code == 0 else result.stderr)

    def claim(self, ident='01.01', claimant='agent.alpha', lease='1h', key='claim.1'):
        return self.project.command('claim_task', dict(ident=ident, claimant=claimant, lease=lease, request_id=key))

    def claims(self):
        return self.project.capture()._tracker.state.get('claims', {})

    def test_another_live_claim_is_refused_identically_with_no_writes(self):
        self.claim()
        for cli_args, name, arguments in ACTIONS:
            with self.subTest(name=name):
                before = files(self.root)
                error = self.cli(*cli_args, '--claimant', 'agent.beta', code=2)['error']
                with self.assertRaises(ApiError) as caught:
                    self.project.command(name, {**arguments, 'claimant': 'agent.beta'})
                api = caught.exception
                self.assertEqual(files(self.root), before)
                self.assertEqual((error['code'], error['details']['reason']), ('conflict', 'claimed_by_other'))
                self.assertEqual((api.code, api.reason, api.publication, api.recovery),
                                 ('conflict', 'claimed_by_other', 'not-started', 'none'))
                self.assertEqual(error['details'], api.details)
                self.assertEqual(error['message'], str(api))
                claim = api.details['claim']
                self.assertEqual((claim['claimant'], claim['tasks'], claim['status']), ('agent.alpha', ['01.01'], 'active'))
        # Undefer is guarded too: defer as the owner, then refuse another claimant.
        self.project.command('defer', dict(ident='01.01', reason='Owner waits.', claimant='agent.alpha'))
        before = files(self.root)
        self.assertEqual(self.cli('undefer', '01.01', '--claimant', 'agent.beta', code=2)['error']['details']['reason'],
                         'claimed_by_other')
        with self.assertRaises(ApiError):
            self.project.command('undefer', dict(ident='01.01', claimant='agent.beta'))
        self.assertEqual(files(self.root), before)

    def test_own_expired_and_unclaimed_work_is_admitted_without_claim_changes(self):
        self.project.command('select', dict(ident='01.01', claimant='agent.beta'))       # unclaimed
        self.project.command('select', dict(clear=True))
        self.claim()
        lease = self.claims()['01.01']
        self.cli('select', '01.01', '--claimant', 'agent.alpha')                          # own live lease
        self.assertEqual(self.claims()['01.01'], lease)                                   # not renewed
        self.project.command('select', dict(clear=True))
        self.project.command('defer', dict(ident='01.01', reason='Wait.', claimant='agent.alpha'))
        self.cli('undefer', '01.01', '--claimant', 'agent.alpha')
        self.project.command('done_task', dict(ident='01.01', message='Done by owner.', claimant='agent.alpha'))
        self.assertEqual(self.claims(), {})                                               # completion ends it, as before
        history = self.cli('status', '01.01', '--history')['data']['claim_history']
        self.assertEqual([e['operation'] for e in history], ['claim', 'end'])
        # An expired lease of another claimant does not block (as for next --claimant).
        self.project.command('add_task', dict(ident='01.03', title='Third'))
        self.claim('01.03', lease='1s', key='claim.3')
        time.sleep(1.2)
        self.cli('select', '01.03', '--reason', 'Expired lease.', '--claimant', 'agent.beta')
        self.assertEqual(self.claims()['01.03']['claimant'], 'agent.alpha')               # never taken over

    def test_joint_units_and_native_rules_are_retained(self):
        for ident in ('02.01', '02.02'):
            self.project.command('add_task', dict(ident=ident, title='Joint ' + ident, unit='pair'))
        self.claim('02.01', key='claim.pair')
        for ident in ('02.01', '02.02'):
            with self.subTest(ident=ident), self.assertRaises(ApiError) as caught:
                self.project.command('select', dict(ident=ident, reason='Other.', claimant='agent.beta'))
            self.assertEqual(caught.exception.details['claim']['tasks'], ['02.01', '02.02'])
        self.project.command('select', dict(ident='02.02', reason='Owner.', claimant='agent.alpha'))
        # The guard never relaxes prerequisites, dispositions or argument rules.
        self.claim('01.01', key='claim.first')
        self.assertEqual(self.cli('done', '01.02', '-m', 'Early.', '--claimant', 'agent.alpha', code=2)['error']['code'],
                         'unmet_prerequisites')
        self.project.command('add_task', dict(ident='03.01', title='Idea', disposition='unplanned', reason='Maybe.'))
        with self.assertRaises(ApiError) as caught:
            self.project.command('select', dict(ident='03.01', claimant='agent.alpha'))
        self.assertNotEqual(caught.exception.reason, 'claimed_by_other')
        for name, arguments in (('select', dict(clear=True, claimant='agent.alpha')),
                                ('sync', dict(claimant='agent.alpha')),
                                ('select', dict(ident='01.01', claimant='not a token'))):
            with self.subTest(name=name, arguments=arguments), self.assertRaises(ApiError) as caught:
                self.project.command(name, arguments)
            self.assertEqual(caught.exception.code, 'invalid_arguments')
        self.assertEqual(self.cli('select', '--clear', '--claimant', 'agent.alpha', code=2)['error']['code'],
                         'invalid_arguments')

    def test_claims_taken_or_renewed_after_review_are_never_overwritten(self):
        reviewed = self.project.command('done_task', dict(ident='01.01', message='Reviewed.', claimant='agent.beta'),
                                        dry_run=True)
        self.cli('claim', '01.01', '--claimant', 'agent.alpha', '--request-id', 'late.claim')
        lease = self.claims()['01.01']
        with self.assertRaises(ApiError) as caught:
            self.project.command('done_task', dict(ident='01.01', message='Reviewed.', claimant='agent.beta'),
                                 expected_revision=reviewed.revision)
        self.assertEqual(caught.exception.reason, 'stale_revision')
        with self.assertRaises(ApiError) as caught:
            self.project.command('done_task', dict(ident='01.01', message='Reviewed.', claimant='agent.beta'))
        self.assertEqual(caught.exception.reason, 'claimed_by_other')
        self.cli('renew', '01.01', '--claimant', 'agent.alpha', '--request-id', 'late.renew')
        renewed = self.claims()['01.01']
        self.assertNotEqual(renewed['expires_at'], lease['expires_at'])
        self.assertEqual(self.cli('select', '01.01', '--claimant', 'agent.beta', code=2)['error']['details']['claim'],
                         {**renewed, 'status': 'active', 'reclaimable': False})
        self.assertEqual(self.claims()['01.01'], renewed)

    def test_independent_claim_writer_races_have_one_winner(self):
        for round in range(4):
            ident = f'04.0{round + 1}'
            self.project.command('add_task', dict(ident=ident, title='Race ' + ident))
            commands = ([sys.executable, '-m', 'queuetie', '--root', str(self.root), 'claim', ident,
                         '--claimant', 'agent.alpha', '--json'],
                        [sys.executable, '-m', 'queuetie', '--root', str(self.root), 'done', ident,
                         '-m', 'Raced.', '--claimant', 'agent.beta', '--json'])
            processes = [subprocess.Popen(c, env=ENV, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                         for c in commands]
            claimed, done = (p.wait(60) == 0 for p in processes)
            for p in processes:
                p.stdout.close(); p.stderr.close()
            with self.subTest(round=round):
                self.assertNotEqual(claimed, done)    # exactly one wins in either order
                tracker = self.project.capture()._tracker
                self.assertEqual(ident in tracker.done, done)
                self.assertEqual(ident in tracker.state['claims'], claimed)

    def test_default_callers_keep_legacy_semantics(self):
        self.claim()
        self.project.command('select', dict(ident='01.01'))
        self.project.command('select', dict(clear=True))
        self.cli('defer', '01.01', '--reason', 'Legacy defer.')
        self.cli('undefer', '01.01')
        self.cli('done', '01.01', '-m', 'Legacy completion.')
        self.assertEqual(self.claims(), {})


if __name__ == '__main__':
    unittest.main()
