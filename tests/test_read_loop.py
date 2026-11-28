"""48.05: `read --stdin` answers JSON-lines requests from one held capture.

The loop probes the revision before each request, answers an unchanged project
from the capture it holds, and captures again only after a change. Each line
gets one response in the `read` envelope, with any `id` echoed.
"""
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from queuetie import read_cli
from queuetie.api import Project
from test_change_reports import files

ROOT = Path(__file__).resolve().parents[1]


def lines(*requests):
    return io.BytesIO(b''.join((r if isinstance(r, bytes) else json.dumps(r).encode()) + b'\n' for r in requests))


class ReadLoopTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.project = Project(self.root)
        self.project.command('initialize')
        for ident, title in [('01.01', 'First'), ('01.02', 'Second')]:
            self.project.command('add_task', dict(ident=ident, title=title, labels=['tag']))

    def run_loop(self, stdin):
        out = io.StringIO()
        code = read_cli.loop(self.root, stdin=stdin, stdout=out)
        return code, [json.loads(line) for line in out.getvalue().splitlines()]

    def single(self, method, args=(), options=None):
        return read_cli.report(self.root, method, json.dumps(list(args)), json.dumps(options or {}))

    def test_responses_match_separate_reads_from_one_capture(self):
        requests = [dict(id=1, method='status', args=['01.01']),
                    dict(id='ctx', method='status', args=['01.02'], options=dict(context=True)),
                    dict(id=3, method='inventory', options=dict(limit=1, offset=1, labels=['tag'])),
                    dict(method='next_task')]
        before = files(self.root)
        capture, calls = Project.capture, []
        def counting(project):
            calls.append(project)
            return capture(project)
        with patch.object(Project, 'capture', counting):
            code, responses = self.run_loop(lines(*requests))
        self.assertEqual(code, 0)
        self.assertEqual(len(calls), 1)  # one capture answers every unchanged request
        self.assertEqual([r.get('id') for r in responses], [1, 'ctx', 3, None])
        for request, response in zip(requests, responses):
            separate = self.single(request['method'], request.get('args', ()), request.get('options'))
            response = {k: v for k, v in response.items() if k != 'id'}
            self.assertEqual(response, separate)
        self.assertEqual(len({r['data']['snapshot']['revision'] for r in responses}), 1)
        self.assertEqual(before, files(self.root))  # reads write nothing

    def test_a_concurrent_write_is_answered_from_a_new_named_capture(self):
        env = dict(os.environ, PYTHONPATH=str(ROOT / 'src'))
        process = subprocess.Popen([sys.executable, '-B', '-m', 'queuetie', '--root', str(self.root), '--json',
                                    'read', '--stdin'], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                   stderr=subprocess.PIPE, text=True, env=env)
        self.addCleanup(process.kill)
        def ask(request):
            process.stdin.write(json.dumps(request) + '\n')
            process.stdin.flush()
            return json.loads(process.stdout.readline())
        first = ask(dict(id=1, method='status', args=['01.01']))
        self.assertEqual(first['data']['report']['priority'], 100)
        self.project.command('edit_task', dict(ident='01.01', changes=dict(priority=7)))
        second = ask(dict(id=2, method='status', args=['01.01']))
        self.assertEqual(second['data']['report']['priority'], 7)
        self.assertNotEqual(second['data']['snapshot']['revision'], first['data']['snapshot']['revision'])
        self.assertEqual(second['data']['snapshot']['revision'], self.project.probe().revision)
        process.stdin.close()
        self.assertEqual(process.wait(timeout=60), 0)
        self.assertEqual(process.stderr.read(), '')

    def test_malformed_and_oversized_lines_are_reported_and_the_loop_continues(self):
        valid = dict(id='ok', method='status', args=['01.01'])
        oversized = b'{"id": 9, "method": "status", "args": ["' + b'x' * read_cli.REQUEST_BYTES + b'"]}'
        code, responses = self.run_loop(lines(
            oversized, b'', b'not json', b'\xff\xfe', b'[1, 2]', b'{"method": "status", "method": "inventory"}',
            dict(id=True, method='status'),
            dict(id=5, method='status', args=['01.01'], extra=1), dict(id=6), dict(id=7, method='status', args=[]),
            dict(id=8, method='status', args=['99.99']), valid))
        self.assertEqual(code, 0)
        reasons = [(r.get('id'), r['ok'], r['error']['details'].get('reason') if not r['ok'] else None) for r in responses]
        self.assertEqual(reasons, [
            (None, False, 'request_too_large'), (None, False, 'invalid_request'), (None, False, 'invalid_request'),
            (None, False, 'invalid_request'), (None, False, 'invalid_request'), (None, False, 'invalid_request'),
            (5, False, 'invalid_request'),
            (6, False, 'invalid_request'), (7, False, None), (8, False, 'unknown_identity'), ('ok', True, None)])
        self.assertTrue(all(r['command'] == 'read' and r['exit_code'] == (0 if r['ok'] else 2) for r in responses))

    def test_oversized_responses_end_of_input_and_interrupts(self):
        with patch.object(read_cli, 'RESPONSE_BYTES', 200):
            code, responses = self.run_loop(lines(dict(id='big', method='status', args=['01.01'])))
        self.assertEqual((code, responses[0]['id'], responses[0]['error']['details']['reason']),
                         (0, 'big', 'response_too_large'))
        self.assertEqual(self.run_loop(io.BytesIO(b'')), (0, []))
        class Interrupted(io.BytesIO):
            def readline(self, *args):
                raise KeyboardInterrupt
        self.assertEqual(read_cli.loop(self.root, stdin=Interrupted(), stdout=io.StringIO()), 130)

    def test_cli_arguments_and_capability(self):
        env = dict(os.environ, PYTHONPATH=str(ROOT / 'src'))
        def cli(*args, stdin=''):
            return subprocess.run([sys.executable, '-B', '-m', 'queuetie', '--root', str(self.root), '--json', *args],
                                  input=stdin, capture_output=True, text=True, env=env, timeout=60)
        for args in (('read', '--stdin', '--method', 'status'), ('read', '--stdin', '--args', '[]'), ('read',)):
            with self.subTest(args=args):
                result = cli(*args)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(json.loads(result.stderr)['error']['code'], 'invalid_arguments')
        result = cli('read', '--stdin', stdin=json.dumps(dict(method='next_task')) + '\n')
        self.assertEqual(result.returncode, 0)
        self.assertTrue(json.loads(result.stdout)['ok'])
        self.assertEqual(read_cli.capability(), dict(version=1, methods=['status', 'inventory', 'next_task'], stdin=True))


if __name__ == '__main__':
    unittest.main()
