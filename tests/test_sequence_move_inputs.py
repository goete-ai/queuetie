"""Public move acquisition: strict bounded JSON, one capture, unchanged authority."""
from contextlib import contextmanager
from copy import deepcopy
import io
import json
import os
from pathlib import Path
import tempfile
from unittest import mock

from queuetie import move_tasks, TaskError
from queuetie.config import Config
from queuetie.moves import MAX_REQUEST_BYTES
from queuetie.operations import edit_task
from queuetie.storage import state_lock
from queuetie.text_input import _bounded_read
from queuetie.tracker import Tracker
from sequence_move_support import MoveCase, inline
from sequence_transfer_support import managed, move, forbid_providers


class MoveInputTests(MoveCase):
    def test_mapping_file_and_stdin_have_equivalent_readonly_reports(self):
        request = move(reason='café 雪\r\nExplicit text')
        original = deepcopy(request)
        path = self.request_file(request)
        before = managed(self.root)
        _, expected = move_tasks(self.root, request, dry_run=True)
        with forbid_providers():
            _, file_report = move_tasks(self.root, request_file=path, dry_run=True)
            with mock.patch('sys.stdin', io.StringIO(json.dumps(request, ensure_ascii=False))):
                stdin_report = self.call('--request-file', '-', '--dry-run')
        self.assertEqual(request, original)
        self.assertEqual(expected, file_report)
        self.assertEqual(expected, stdin_report)
        self.assertEqual(before, managed(self.root))
        expected['request']['source']['01.02']['position'] = 999
        expected['memberships']['01.02']['after']['sequence'] = 'not-authority'
        self.assertEqual(request, original)
        self.assertEqual(before, managed(self.root))

    def test_literal_dash_file_is_distinct_from_stdin(self):
        path = self.request_file(move(), '-')
        with mock.patch('sys.stdin', io.StringIO('not JSON')), mock.patch('os.getcwd', return_value=str(self.root)):
            # Path objects always designate a file, including Path('-').
            _, report = move_tasks(self.root, request_file=path, dry_run=True)
        self.assertTrue(report['can_apply'])
        self.assertTrue(self.call('--request-file', path, '--dry-run')['can_apply'])

    def test_short_stdin_reads_continue_through_eof_and_are_not_repeated(self):
        raw = json.dumps(move()).encode()
        class Short:
            calls = 0
            def read(self, count):
                self.calls += 1
                value = raw[self.calls-1:self.calls]
                return value
        stream = Short()
        with mock.patch('sys.stdin', stream):
            tracker, report = move_tasks(self.root, request_file='-')
        self.assertTrue(report['changed'])
        self.assertEqual(stream.calls, len(raw) + 1)
        self.assertEqual(tracker.sequences['beta'].items, ('01.02', '02.01'))

    def test_exact_request_input_limit_and_one_byte_over(self):
        content = json.dumps(move()).encode('utf-8')
        maximum = content + b' ' * (MAX_REQUEST_BYTES-len(content))
        with mock.patch('sys.stdin', io.BytesIO(maximum)):
            _, report = move_tasks(self.root, request_file='-', dry_run=True)
        self.assertTrue(report['can_apply'])
        before = managed(self.root)
        for value in (maximum+b' ', 'é' * (MAX_REQUEST_BYTES // 2 + 1)):
            with self.subTest(kind=type(value).__name__), mock.patch('sys.stdin',
                    io.BytesIO(value) if isinstance(value, bytes) else io.StringIO(value)):
                with self.assertRaises(TaskError) as raised:
                    move_tasks(self.root, request_file='-')
            self.assertEqual(raised.exception.code, 'invalid_data')
            self.assertEqual(before, managed(self.root))

    def test_request_depth_and_canonical_ascii_budget_are_bounded(self):
        for value in ({'targets': ['01.02'], 'reason': 'é' * (MAX_REQUEST_BYTES // 5)},
                      {'targets': ['01.02'], 'nested': [[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[0]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]}):
            with self.subTest(value=list(value)), self.assertRaises(TaskError) as raised:
                move_tasks(self.root, value, dry_run=True)
            self.assertEqual(raised.exception.code, 'invalid_arguments')
            self.assertIn(raised.exception.details['reason'], ('json_too_large', 'json_too_deep'))

    def test_mapping_rejects_cycles_subclasses_and_conversion_hooks(self):
        called = []
        class Evil(dict):
            def __deepcopy__(self, memo):
                called.append('deepcopy'); return {}
            def items(self):
                called.append('items'); return []
        class Other:
            def __deepcopy__(self, memo):
                called.append('other'); return None
        cycle = {}; cycle['source'] = cycle
        for request in (Evil(move()), dict(move(), reason=Other()), cycle):
            with self.subTest(kind=type(request).__name__), self.assertRaises(TaskError):
                move_tasks(self.root, request, dry_run=True)
        self.assertEqual(called, [])

    def test_duplicate_json_keys_are_not_last_value_wins(self):
        path = self.root / 'duplicate.json'
        path.write_text(json.dumps(move())[:-1] + ', "destination": "empty"}')
        saved = managed(self.root)
        error = self.call('--request-file', path, code=2)
        self.assertEqual(error['code'], 'invalid_data')
        self.assertIn('duplicate JSON key', error['message'])
        self.assertEqual(saved, managed(self.root))

    def test_nonobject_json_is_an_invalid_request_not_a_partial_batch(self):
        for value in ([], None, 1, 'text'):
            path = self.request_file(value)
            saved = managed(self.root)
            self.assertEqual(self.call('--request-file', path, code=2)['code'], 'invalid_arguments')
            self.assertEqual(saved, managed(self.root))

    def test_unknown_request_fields_and_bad_shapes_reject_atomically(self):
        for request in (dict(move(), extra=True), dict(move(), position=True), dict(move(), source=[]),
                        dict(move(), actions={'all': True}), dict(move(), expected_revision='bad'),
                        dict(move(), include_optional=1)):
            with self.subTest(request=request):
                path = self.request_file(request)
                saved = managed(self.root)
                self.assertEqual(self.call('--request-file', path, code=2)['code'], 'invalid_arguments')
                self.assertEqual(saved, managed(self.root))

    def test_utf8_nonfinite_numbers_and_surrogates_are_invalid_data(self):
        path = self.root / 'bad.json'
        for raw in (b'\xff', b'{"value": NaN}', b'{"value": Infinity}', b'{"value": "\\ud800"}',
                    b'{"value": 1e9999}', b'{broken', b'{"reason":"x\x00"}'):
            with self.subTest(raw=raw):
                path.write_bytes(raw)
                saved = managed(self.root)
                self.assertEqual(self.call('--request-file', path, code=2)['code'], 'invalid_data')
                self.assertEqual(saved, managed(self.root))

    def test_missing_file_is_io_error_and_fifo_is_rejected_without_blocking(self):
        self.assertEqual(self.call('--request-file', self.root / 'absent.json', code=2)['code'], 'io_error')
        path = self.root / 'fifo'; os.mkfifo(path)
        saved = managed(self.root)
        self.assertEqual(self.call('--request-file', path, code=2)['code'], 'invalid_data')
        self.assertEqual(saved, managed(self.root))

    def test_managed_files_hardlinks_and_symlinks_cannot_be_input(self):
        config = Config.load(self.root)
        for path in config.managed_paths():
            if not path.exists():
                continue
            with self.subTest(path=path.name):
                saved = managed(self.root)
                self.assertEqual(self.call('--request-file', path, code=2)['code'], 'invalid_data')
                self.assertEqual(saved, managed(self.root))
        for kind in ('hard', 'symbolic'):
            path = self.root / (kind + '.json')
            if kind == 'hard': os.link(config.tasks, path)
            else: path.symlink_to(config.tasks)
            saved = managed(self.root)
            self.assertEqual(self.call('--request-file', path, code=2)['code'], 'invalid_data')
            self.assertEqual(saved, managed(self.root))

    def test_captured_input_is_not_reread_after_an_external_edit(self):
        path = self.request_file(move())
        def read(stream, limit, kind):
            text = _bounded_read(stream, limit, kind)
            path.write_text(json.dumps(move(destination='empty')))
            return text
        with mock.patch('queuetie.text_input._bounded_read', side_effect=read) as capture:
            tracker, _ = move_tasks(self.root, request_file=path)
        self.assertEqual(capture.call_count, 1)
        self.assertEqual(tracker.sequences['beta'].items, ('01.02', '02.01'))
        self.assertEqual(tracker.sequences['empty'].items, ())

    def test_config_change_during_input_is_a_conflict_not_new_authority(self):
        path = self.request_file(move())
        changed = []
        def read(stream, limit, kind):
            text = _bounded_read(stream, limit, kind)
            config = self.root / 'queuetie.toml'
            config.write_bytes(config.read_bytes() + b'\n# independently edited\n')
            changed.append(managed(self.root))
            return text
        with mock.patch('queuetie.text_input._bounded_read', side_effect=read):
            error = self.call('--request-file', path, code=2)
        self.assertEqual(error['code'], 'conflict')
        self.assertEqual(managed(self.root), changed[0])

    def test_source_rebinding_to_managed_output_is_rechecked_at_writer_lock(self):
        path = self.request_file(move())
        changed = []
        @contextmanager
        def lock(root):
            path.unlink(); path.symlink_to(self.root / 'TASKS.md')
            changed.append(managed(self.root))
            with state_lock(root) as held:
                yield held
        with mock.patch('queuetie.sequence_transfer_operations.state_lock', side_effect=lock):
            error = self.call('--request-file', path, code=2)
        self.assertEqual(error['code'], 'invalid_data')
        self.assertEqual(managed(self.root), changed[0])
        self.assertFalse(Tracker(self.root).state.get('sequence_transfers'))

    def test_revision_keyword_cannot_overwrite_a_file_or_mapping_token(self):
        _, preview = move_tasks(self.root, move(), dry_run=True)
        request = dict(move(), expected_revision=preview['revision'])
        path = self.request_file(request)
        saved = managed(self.root)
        for fields in ({'request': request}, {'request_file': path}):
            with self.subTest(fields=list(fields)), self.assertRaises(TaskError) as raised:
                move_tasks(self.root, **fields, expected_revision=preview['revision'])
            self.assertEqual(raised.exception.code, 'invalid_arguments')
        self.assertEqual(saved, managed(self.root))

    def test_api_invalid_modes_do_not_discover_read_or_write(self):
        values = ({}, {'request': move(), 'request_file': '-'}, {'request': move(), 'dry_run': 1},
                  {'request_file': 12}, {'request': move(), 'expected_revision': 'bad'})
        with mock.patch('queuetie.config.Config.load', side_effect=AssertionError('no read')):
            for fields in values:
                with self.subTest(fields=fields), self.assertRaises(TaskError) as raised:
                    move_tasks(self.root, **fields)
                self.assertEqual(raised.exception.code, 'invalid_arguments')
