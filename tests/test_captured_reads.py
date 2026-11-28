"""Captured CLI reads expose native report identity without recapture (01.16)."""
from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from queuetie.api import ApiError, Project, QueryResult, Snapshot
from queuetie.cli import main
from queuetie.read_cli import report, REQUEST_BYTES, RESPONSE_BYTES, ERROR_BYTES
from test_change_reports import files


class CapturedReadTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.project = Project(self.root)
        self.project.command('initialize')
        for ident, title in [('01.01', 'First'), ('01.02', 'Second')]:
            self.project.command('add_task', dict(ident=ident, title=title, labels=['tag']))

    def cli(self, *arguments, code=0):
        with redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err:
            try:
                actual = main(['--root', str(self.root), *arguments, '--json'])
            except SystemExit as error:
                actual = error.code
        self.assertEqual(code, actual, out.getvalue() + err.getvalue())
        self.assertEqual('', err.getvalue() if not code else out.getvalue())
        raw = out.getvalue() if not code else err.getvalue()
        self.assertLessEqual(len(raw.encode()), RESPONSE_BYTES if not code else ERROR_BYTES)
        return json.loads(raw)

    def read(self, method, args=(), options=None, code=0):
        return self.cli('read', '--method', method, '--args', json.dumps(args),
                        '--options', json.dumps(options or {}), code=code)

    def test_native_parity_one_capture_read_only_and_old_commands_unchanged(self):
        before = files(self.root)
        snapshot = self.project.capture()
        cursor = self.project.probe().data['cursor']
        cases = [('status', ['01.01'], {field: True}, ['status', '01.01', '--' + field])
                 for field in ('context', 'history', 'dependencies')]
        cases += [('inventory', [], dict(limit=1, offset=1, labels=['tag'], sort='title'),
                   ['status', '--all', '--limit', '1', '--offset', '1', '--label', 'tag', '--sort', 'title']),
                  ('next_task', [], {}, ['next'])]
        capture = Project.capture
        for method, args, options, old in cases:
            with self.subTest(method=method, options=options):
                calls = []
                def count(project):
                    calls.append(project)
                    return capture(project)
                with patch.object(Project, 'capture', count), \
                     patch('queuetie.changes.probe', side_effect=AssertionError('recaptured identity')):
                    data = self.read(method, args, options)['data']
                self.assertEqual(1, len(calls))
                self.assertEqual(dict(version=1, root=str(self.root), revision=snapshot.revision, cursor=cursor),
                                 data['snapshot'])
                native = getattr(snapshot, method)(*args, **options).data
                self.assertEqual(native, data['report'])
                self.assertEqual(native, self.cli(*old)['data'])
        self.assertEqual(before, files(self.root))

    def test_captured_identity_survives_later_publication_and_cursor_recovers(self):
        old = self.project.capture()
        capture = Project.capture
        def publish_after_capture(project):
            held = capture(project)
            self.project.command('edit_task', dict(ident='01.01', changes={'title': 'Later'}))
            return held
        with patch.object(Project, 'capture', publish_after_capture):
            data = self.read('status', ['01.01'], {'context': True})['data']
        self.assertEqual(data['report'], old.status('01.01', context=True).data)
        self.assertEqual(data['snapshot']['revision'], old.revision)
        current = self.project.probe()
        self.assertNotEqual(current.revision, old.revision)
        changes = self.cli('revision', '--since', data['snapshot']['cursor'])['data']['changes']
        self.assertEqual((changes['from_revision'], changes['to_revision']), (old.revision, current.revision))

    def test_refusal_identity_and_native_error_survive_without_publication(self):
        self.project.command('defer', dict(ident='01.01', indefinite=True, reason='Wait'))
        snapshot = self.project.capture()
        before = files(self.root)
        with self.assertRaises(ApiError) as caught:
            snapshot.next_task()
        error = self.read('next_task', code=2)['error']
        self.assertEqual(error['code'], caught.exception.code)
        identity = error['details'].pop('snapshot')
        self.assertEqual(error['details'], caught.exception.details)
        self.assertEqual(identity['revision'], snapshot.revision)
        self.assertEqual(identity['cursor'], self.project.probe().data['cursor'])
        self.assertEqual(files(self.root), before)

    def test_invalid_and_unbounded_requests_refuse_before_capture(self):
        cases = [('inventory', '[]', '{}'), ('inventory', '[]', '{"limit":null}'),
                 ('inventory', '[]', '{"limit":true}'), ('inventory', '[]', '{"limit":1001}'),
                 ('inventory', '[]', '{"limit":1,"labels":"tag"}'),
                 ('inventory', '[]', '{"limit":1,"sort":{}}'),
                 ('inventory', '[]', '{"limit":1,"limit":2}'),
                 ('inventory', '[]', '{"limit":1,"offset":NaN}'),
                 ('inventory', '[]', '{"limit":1,"search":"' + 'x' * REQUEST_BYTES + '"}'),
                 ('status', '[]', '{}'), ('status', '["01.01"]', '{"context":1}'),
                 ('status', '["\\ud800"]', '{}'), ('status', '["01.01"]', '{"write":true}'),
                 ('next_task', '["01.01"]', '{}'), ('next_task', '[]', '{"claimant":{}}'),
                 ('command', '[]', '{}')]
        before = files(self.root)
        with patch.object(Project, 'capture', side_effect=AssertionError('bad request captured')):
            for method, args, options in cases:
                with self.subTest(method=method, args=args, options=options[:80]):
                    response = self.cli('read', '--method', method, '--args', args,
                                        '--options', options, code=2)
                    self.assertEqual('invalid_arguments', response['error']['code'])
                    self.assertNotIn('snapshot', response['error']['details'])
        self.assertEqual(files(self.root), before)

    def test_response_limit_refuses_whole_result_with_captured_identity(self):
        snapshot = self.project.capture()
        huge = QueryResult(self.root, snapshot.revision, {'description': '界' * RESPONSE_BYTES})
        with patch.object(Snapshot, 'status', return_value=huge):
            error = self.read('status', ['01.01'], code=2)['error']
        self.assertEqual('invalid_arguments', error['code'])
        self.assertEqual('response_too_large', error['details']['reason'])
        self.assertEqual(snapshot.revision, error['details']['snapshot']['revision'])

    def test_capture_failure_has_no_fabricated_identity(self):
        with patch.object(Project, 'capture', side_effect=ApiError('read denied', code='io_error')):
            error = self.read('status', ['01.01'], code=2)['error']
        self.assertEqual('io_error', error['code'])
        self.assertNotIn('snapshot', error['details'])

    def test_oversized_capture_failure_is_bounded_without_fabricated_identity(self):
        with patch.object(Project, 'capture', side_effect=ApiError('x' * ERROR_BYTES, code='io_error')):
            error = self.read('status', ['01.01'], code=2)['error']
        self.assertEqual('response_too_large', error['details']['reason'])
        self.assertNotIn('snapshot', error['details'])

    def test_watch_announces_read_methods_but_other_reports_keep_old_shape(self):
        start = self.cli('watch', '--timeout', '0')['data']
        self.assertEqual(start['read_reports'], dict(version=1, methods=['status', 'inventory', 'next_task'], stdin=True))
        self.assertEqual({'revision', 'cursor'}, set(self.cli('revision')['data']))
        self.assertNotIn('snapshot', self.cli('status', '01.01')['data'])

    def test_unknown_method_cannot_dispatch_private_or_mutating_operations(self):
        for method in ('command', '_tracker', '__class__', 'done_task'):
            with self.subTest(method=method), self.assertRaisesRegex(Exception, 'unsupported read method'):
                report(self.root, method, '[]', '{}')


if __name__ == '__main__':
    unittest.main()
