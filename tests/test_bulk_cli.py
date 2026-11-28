"""48.02: `queuetie apply` previews and publishes bulk request files.

The verb runs Project.preview and Project.apply on the unchanged request
schema. Applying needs a token: the preview's proposal revision, or the
whole-generation revision `queuetie revision` prints, which lets a script skip
a preview that costs about as much as the apply.
"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from queuetie.api import ApiError, Project
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker
from test_bulk_preview import delivery, edit, files, request

ROOT = Path(__file__).resolve().parents[1]
PARAGRAPH = 'Every member follows the shared delivery policy.'


class BulkCliTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='qt bulk cli ')
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name).resolve()
        self.root = self.base / 'tasks'
        self.project = Project(self.root)
        self.project.command('initialize')

    def cli(self, *args, expected=0, root=None, stdin=None):
        env = dict(os.environ, PYTHONPATH=str(ROOT / 'src'))
        result = subprocess.run([sys.executable, '-B', '-m', 'queuetie', '--root', str(root or self.root), *args],
                                env=env, capture_output=True, text=True, input=stdin, timeout=120)
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        self.assertNotIn('Traceback', result.stderr)
        return result

    def data(self, *args, expected=0, root=None, stdin=None):
        result = self.cli('--json', *args, expected=expected, root=root, stdin=stdin)
        return json.loads(result.stdout if expected == 0 else result.stderr)

    def write(self, raw, name='ops.json'):
        path = self.base / name
        path.write_text(json.dumps(raw))
        return path

    def token(self, root=None):
        return self.data('revision', root=root)['data']['revision']

    def tasks(self, count):
        created = self.project.preview(request(*[dict(kind='create', ref=f't{n}', title=f'Task {n}',
                                                       description=f'Original {n}.') for n in range(count)],
                                               key='setup:create'))
        self.project.apply(request(*[dict(kind='create', ref=f't{n}', title=f'Task {n}', description=f'Original {n}.')
                                     for n in range(count)], key='setup:create'), expected_revision=created.revision)
        return sorted(Tracker(self.root).tasks)

    def paragraph_request(self, ids, key='script:policy-v1'):
        tracker = Tracker(self.root)
        return request(*[edit(i, description=tracker.tasks[i].description + '\n\n' + PARAGRAPH) for i in ids], key=key)

    def test_reported_case_is_one_revision_and_one_apply(self):
        ids = self.tasks(210)
        events = len(Tracker(self.root).state.get('sequence_transfers', []))
        path = self.write(self.paragraph_request(ids))
        result = self.data('apply', '--request-file', str(path), '--expected-revision', self.token())['data']
        self.assertTrue(result['changed'])
        self.assertFalse(result['already_applied'])
        self.assertEqual(len(result['operations']), 210)
        tracker = Tracker(self.root)
        self.assertTrue(all(tracker.tasks[i].description.endswith(PARAGRAPH) for i in ids))
        # One publication: a single retained bulk event for all 210 edits.
        self.assertEqual(len(tracker.state['sequence_transfers']), events + 1)
        self.cli('check', '--generated', '--strict-evidence')

    def test_preview_then_apply_and_python_parity(self):
        ids = self.tasks(3)
        raw = self.paragraph_request(ids)
        path = self.write(raw)
        before = files(self.root)
        preview = self.data('apply', '--request-file', str(path), '--dry-run')['data']
        self.assertEqual(before, files(self.root))  # a preview writes nothing
        self.assertEqual(preview, self.project.preview(raw).data)
        self.assertTrue(preview['can_apply'])
        detailed = self.data('apply', '--request-file', str(path), '--dry-run', '--detail')['data']
        self.assertEqual(detailed, self.project.preview(raw, detail=True).data)
        text = self.cli('apply', '--request-file', str(path), '--dry-run').stdout
        self.assertIn('Proposal revision: ' + preview['revision'], text)
        self.assertIn('--expected-revision ' + preview['revision'], text)
        # The same request and token kind give the same result through Python.
        twin = self.base / 'twin'
        shutil.copytree(self.root, twin)
        cli = self.data('apply', '--request-file', '-', '--expected-revision', preview['revision'],
                        stdin=json.dumps(raw))['data']
        python = Project(twin).apply(raw, expected_revision=Project(twin).preview(raw).revision).data
        volatile = {'operation_id', 'revision'}
        self.assertEqual({k: v for k, v in cli.items() if k not in volatile},
                         {k: v for k, v in python.items() if k not in volatile})
        self.assertEqual((self.root / 'TASKS.md').read_bytes(), (twin / 'TASKS.md').read_bytes())
        # Python accepts a whole-generation token too.
        again = request(edit(ids[0], priority=7), key='script:priority')
        self.assertTrue(Project(twin).apply(again, expected_revision=Project(twin).capture().revision).changed)

    def test_stale_tokens_invalid_members_and_missing_consent_publish_nothing(self):
        ids = self.tasks(2)
        path = self.write(self.paragraph_request(ids))
        generation = self.token()
        proposal = self.data('apply', '--request-file', str(path), '--dry-run')['data']['revision']
        self.cli('edit', ids[1], '--priority', '5')  # a concurrent writer
        before = files(self.root)
        for token in (generation, proposal):
            with self.subTest(token=token):
                error = self.data('apply', '--request-file', str(path), '--expected-revision', token, expected=2)['error']
                self.assertEqual((error['code'], error['details']['reason'], error['details']['publication']),
                                 ('conflict', 'stale_revision', 'not-started'))
                self.assertEqual(before, files(self.root))
        invalid = self.write(request(edit(ids[0], priority=3), edit('09.99', priority=4), key='script:invalid'), 'bad.json')
        self.data('apply', '--request-file', str(invalid), '--expected-revision', self.token(), expected=2)
        self.assertEqual(before, files(self.root))
        # A generation token approves nothing: consequences must be named in the request.
        self.project.command('add_task', dict(ident='G42.1', title='Accept parser'))
        self.project.command('change_milestone', dict(operation='add', ident='parser', title='Parser',
                                                      items=[ids[0]], gate='G42.1', convert_gate=True))
        grow = request(dict(kind='create', ref='new', title='Parse input'),
                       delivery({'milestones': {'parser': {'items': [ids[0], '$new']}}}), key='script:grow')
        before = files(self.root)
        error = self.data('apply', '--request-file', str(self.write(grow, 'grow.json')),
                          '--expected-revision', self.token(), expected=2)['error']
        self.assertEqual(error['details']['reason'], 'reconciliation_required')
        self.assertEqual(error['details']['missing_actions']['acknowledge_gates'], ['G42.1'])
        self.assertEqual(before, files(self.root))
        grow['operations'][1]['request']['actions'] = {'acknowledge_gates': ['G42.1']}
        result = self.data('apply', '--request-file', str(self.write(grow, 'grow.json')),
                           '--expected-revision', self.token())['data']
        self.assertEqual(result['created_ids'], {'new': '01.03'})

    def test_exact_retry_and_interrupted_retry_with_a_generation_token(self):
        ids = self.tasks(2)
        raw = self.paragraph_request(ids)
        path = self.write(raw)
        token = self.token()
        first = self.data('apply', '--request-file', str(path), '--expected-revision', token)['data']
        settled = files(self.root)
        retry = self.data('apply', '--request-file', str(path), '--expected-revision', token)['data']
        self.assertTrue(retry['already_applied'])
        self.assertFalse(retry['changed'])
        self.assertEqual(retry['operation_id'], first['operation_id'])
        self.assertEqual(settled, files(self.root))
        # An apply interrupted after its catalogue write is recovered once by a
        # retry carrying the same generation token.
        second = self.paragraph_request(ids, key='script:policy-v2')
        token = self.token()
        calls = []
        def write(target, text):
            calls.append(target)
            atomic_write(target, text)
            if len(calls) == 2:
                raise OSError('injected after replace')
        with mock.patch('queuetie.operations.atomic_write', side_effect=write), self.assertRaises(ApiError):
            self.project.apply(second, expected_revision=token)
        self.assertIsNotNone(Tracker(self.root, _allow_pending_transfer=True).state.get('pending_transfer'))
        recovered = self.data('apply', '--request-file', str(self.write(second, 'v2.json')),
                              '--expected-revision', token)['data']
        self.assertTrue(recovered['changed'] or recovered['already_applied'])
        tracker = Tracker(self.root)
        self.assertIsNone(tracker.state.get('pending_transfer'))
        self.assertTrue(all(tracker.tasks[i].description.count(PARAGRAPH) == 2 for i in ids))
        self.cli('check', '--generated', '--strict-evidence')

    def test_arguments_are_checked_before_any_project_work(self):
        self.tasks(1)
        path = self.write(request(edit('01.01', priority=2)))
        before = files(self.root)
        cases = ((['--request-file', str(path)], 'requires --expected-revision'),
                 (['--request-file', str(path), '--dry-run', '--expected-revision', '0' * 64], 'omit it with --dry-run'),
                 (['--request-file', str(path), '--detail', '--expected-revision', '0' * 64], '--detail requires --dry-run'))
        for args, message in cases:
            with self.subTest(args=args):
                self.assertIn(message, self.cli('apply', *args, expected=2).stderr)
        (self.base / 'broken.json').write_text('{"schema_version": 1,')
        self.data('apply', '--request-file', str(self.base / 'broken.json'), '--dry-run', expected=2)
        self.assertEqual(before, files(self.root))
        # --progress reports phases on stderr without changing stdout.
        result = self.cli('--json', 'apply', '--request-file', str(path), '--expected-revision', self.token(), '--progress')
        phases = [json.loads(line)['phase'] for line in result.stderr.splitlines() if line.startswith('{')]
        self.assertIn('publication', phases)
        self.assertTrue(json.loads(result.stdout)['data']['changed'])


if __name__ == '__main__':
    unittest.main()
