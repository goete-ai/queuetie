"""Exercise the versioned output boundary, not English-message classification."""
from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock
from queuetie.cli import main, COMMANDS
from queuetie.contract import failure, success, wants_json
from queuetie.errors import TaskError, require, ERROR_CODES
from queuetie.operations import initialize, add_task, done_task
from queuetie.storage import atomic_write


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='queuetie-contract-')
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def run_cli(self, *args, code=0):
        with redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err:
            try:
                actual = main(['--root', str(self.root), *args, '--json'])
            except SystemExit as error:
                actual = error.code
        self.assertEqual(code, actual, out.getvalue() + err.getvalue())
        self.assertEqual('', err.getvalue() if code in (0, 1, 3) else out.getvalue())
        envelope = json.loads(out.getvalue() if code in (0, 1, 3) else err.getvalue())
        self.assertEqual(envelope['schema_version'], 1)
        self.assertEqual(envelope['exit_code'], code)
        self.assertEqual(envelope['ok'], code in (0, 1, 3))
        self.assertNotIn('Traceback', str(envelope))
        return envelope

    def test_module_invocation_uses_the_same_json_contract(self):
        import os, sys
        from contract_scenario import run_scenario
        root = Path(__file__).resolve().parents[1]
        result = run_scenario([sys.executable, '-m', 'queuetie'], self.root/'module',
                              env=dict(os.environ, PYTHONPATH=str(root/'src')))
        self.assertTrue(result['passed'])

    def test_every_canonical_command_has_a_versioned_success(self):
        bulk = self.root.parent / (self.root.name + '-bulk.json')
        bulk.write_text(json.dumps(dict(schema_version=1, request_id='contract:bulk',
                                        operations=[dict(kind='edit', target='01.01', changes=dict(priority=11))])))
        cases = [('init',), ('add', '--title', 'Café'), ('edit', '01.01', '--priority', '12'),
                 ('apply', '--request-file', str(bulk), '--dry-run'),
                 ('rename', '--release', 'r1=r2', '--dry-run'),
                 ('reorder', 'seq-a', '--sequence', '--first', '--dry-run'),
                 ('prerequisites', 'task:01.01:completion'),
                 ('disposition', '01.01', '--to', 'unplanned', '--reason', 'Review', '--dry-run'),
                 ('move', '01.01', '--source', '01.01=none', '--detach'),
                 ('note', '01.01', '-m', 'Progress, not completion'), ('baseline', 'record', 'review-1'),
                 ('status', '01.01'), ('next', '--id'), ('plan',), ('select', '01.01'), ('select', '--clear'),
                 ('defer', '01.01', '--reason', 'Wait'), ('undefer', '01.01'),
                 ('claim', '01.01', '--claimant', 'agent-a'), ('renew', '01.01', '--claimant', 'agent-a'),
                 ('takeover', '01.01', '--claimant', 'agent-b', '--force', '--reason', 'Handoff'),
                 ('release', '01.01', '--claimant', 'agent-b'),
                 ('done', '01.01', '-m', 'Verified'), ('reopen', '01.01', '--reason', 'Review'),
                 ('remove', '01.01'), ('restore', '01.01'), ('sync',), ('check', '--generated'),
                 ('compare', str(self.root / 'TASKS.md')), ('revision',), ('watch', '--timeout', '0'),
                 ('read', '--method', 'inventory', '--options', '{"limit":1}'),
                 ('providers', 'list', '--no-user-config', '--no-user-directory', '--no-entry-points',
                  '--trust-store', str(self.root.parent / (self.root.name + '-provider-trust'))),
                 ('model', 'describe', '--provider', 'missing', '--spec', 'opaque',
                  '--no-user-config', '--no-user-directory', '--no-entry-points',
                  '--trust-store', str(self.root.parent / (self.root.name + '-provider-trust')))]
        seen = set()
        for args in cases:
            if args[0] == 'rename':
                from queuetie.release_ops import change_release
                add_task(self.root, 'G09.1', title='Release gate')
                change_release(self.root, 'add', 'r1', title='Release', gate='G09.1', convert_gate=True)
            if args[0] == 'reorder':
                from queuetie.sequence_ops import change_sequence
                change_sequence(self.root, 'add', 'seq-a', title='A', items=[])
            with self.subTest(args=args):
                envelope = self.run_cli(*args)
                self.assertEqual(envelope['command'], args[0]); seen.add(args[0])
                self.assertIn('data', envelope)
        self.assertEqual(seen, set(COMMANDS))

    def test_every_command_usage_error_is_structured_before_project_access(self):
        with mock.patch('queuetie.cli.discover_root') as discover, mock.patch('queuetie.config.Config.load') as load:
            for command in COMMANDS:
                with self.subTest(command=command):
                    self.assertEqual(self.run_cli(command, '--not-an-option', code=2)['error']['code'], 'invalid_arguments')
            discover.assert_not_called(); load.assert_not_called()
        self.assertEqual(list(self.root.iterdir()), [])

    def test_unknown_identity_prerequisite_and_conflict_are_distinct(self):
        initialize(self.root); add_task(self.root, '01.01', title='First')
        add_task(self.root, '01.02', title='Dependent', requires=['01.01'])
        for args, expected in [(('status', '99.99'), 'unknown_identity'),
                               (('done', '01.02', '--no-message'), 'unmet_prerequisites'),
                               (('add', '01.01', '--title', 'Duplicate'), 'conflict')]:
            with self.subTest(args=args):
                self.assertEqual(self.run_cli(*args, code=2)['error']['code'], expected)
        self.assertEqual(self.run_cli('done', '01.02', '--no-message', code=2)['error']['details']['blockers'], ['01.01'])

    def test_error_categories_do_not_depend_on_message_wording(self):
        for code in ERROR_CODES:
            with self.assertRaises(TaskError) as error:
                require(False, 'Entirely different words 雪', code=code, details={'task': '01.01'})
            serialized = failure('done', error.exception)
            self.assertEqual(serialized['error']['code'], code)
            self.assertEqual(serialized['error']['details'], {'task': '01.01'})

    def test_usage_options_do_not_read_literal_json_values_as_flags(self):
        self.assertFalse(wants_json(['add','--title=--json']))
        self.assertFalse(wants_json(['status','--','--json']))
        self.assertTrue(wants_json(['--json','status','--','--json']))
        self.assertTrue(wants_json(['status','--json']))

    def test_plain_errors_remain_readable_without_json(self):
        initialize(self.root)
        with redirect_stderr(io.StringIO()) as err:
            self.assertEqual(main(['--root', str(self.root), 'status', '99.99']), 2)
        self.assertEqual(err.getvalue(), 'queuetie: unknown task 99.99\n')

    def test_help_and_version_remain_explicit_human_meta_actions(self):
        for args in (['--help'], ['--version'], ['status', '--help']):
            with redirect_stdout(io.StringIO()) as out:
                with self.assertRaises(SystemExit) as exit:
                    main(['--json', *args])
            self.assertEqual(exit.exception.code, 0)
            self.assertIn('queuetie', out.getvalue())
        self.assertEqual(list(self.root.iterdir()), [])

    def test_empty_inventory_and_ready_list_keep_data_types(self):
        initialize(self.root)
        self.assertEqual(self.run_cli('status','--all')['data']['items'], [])
        self.assertEqual(self.run_cli('plan','--ready')['data'], [])
        self.assertEqual(self.run_cli('status','--sequence')['data'], {'sequences': []})
        self.assertEqual(self.run_cli('plan','--id')['data']['forecast'], [])

    def test_compare_difference_has_valid_data_and_exit_one(self):
        initialize(self.root); add_task(self.root, '01.01', title='First')
        incoming = self.root / 'incoming.md'
        incoming.write_bytes((self.root/'TASKS.md').read_bytes().replace(b'"priority": 100', b'"priority": 2'))
        row = self.run_cli('compare', str(incoming), code=1)
        self.assertEqual(row['data']['metadata_changes'][0]['task'], '01.01')

    def test_invalid_utf8_and_invalid_state_are_invalid_data(self):
        initialize(self.root); add_task(self.root, '01.01', title='First')
        message = self.root / 'bad.txt'; message.write_bytes(b'\xff')
        self.assertEqual(self.run_cli('done','01.01','--message-file',str(message),code=2)['error']['code'], 'invalid_data')
        (self.root/'task-state.json').write_text('{broken')
        self.assertEqual(self.run_cli('status', code=2)['error']['code'], 'invalid_data')

    def test_pending_recovery_and_conflicting_generation_are_different(self):
        initialize(self.root); add_task(self.root, '01.01', title='First')
        def stop(path, text):
            atomic_write(path, text)
            if path.name == 'DONE.md': raise OSError('injected crash')
        with mock.patch('queuetie.operations.atomic_write', side_effect=stop):
            error = self.run_cli('done', '01.01', '--no-message', code=2)['error']
        self.assertEqual(error['code'], 'io_error')
        self.assertEqual(error['details']['publication'], 'may-have-started')
        self.assertEqual(self.run_cli('status', code=2)['error']['code'], 'recovery_pending')
        path = self.root/'TASKS.md'; original = path.read_bytes(); path.write_bytes(original+b'\nUser change\n')
        self.assertEqual(self.run_cli('sync', code=2)['error']['code'], 'conflict')
        self.assertTrue(path.read_bytes().endswith(b'User change\n'))
        path.write_bytes(original)
        self.run_cli('sync'); self.run_cli('check', '--generated','--strict-evidence')

    def test_root_discovery_failure_is_inside_expected_error_boundary(self):
        with mock.patch('queuetie.cli.discover_root', side_effect=OSError('cwd unavailable')):
            with redirect_stderr(io.StringIO()) as err:
                self.assertEqual(main(['status', '--json']), 2)
        self.assertEqual(json.loads(err.getvalue())['error']['code'], 'io_error')

    def test_broken_output_pipe_keeps_existing_exit_zero_behavior(self):
        initialize(self.root)
        with mock.patch('queuetie.contract.write_json', side_effect=BrokenPipeError):
            # CLI imports its writer locally; exercise that exact binding.
            with mock.patch('queuetie.cli.write_json', side_effect=BrokenPipeError):
                self.assertEqual(main(['--root',str(self.root),'status','--json']), 0)

    def test_interrupt_is_structured_without_claiming_rollback(self):
        initialize(self.root)
        with mock.patch('queuetie.cli.Tracker', side_effect=KeyboardInterrupt):
            row = self.run_cli('status', code=130)
        self.assertEqual(row['error']['code'], 'interrupted')
        self.assertIn('sync', row['error']['message'])

    def test_input_file_io_failures_are_not_misclassified_as_invalid_text(self):
        initialize(self.root); add_task(self.root, '01.01', title='First')
        for path in (self.root/'missing.md', self.root):
            for args in [('done','01.01','--message-file',str(path)),
                         ('edit','01.01','--description-file',str(path)),
                         ('compare',str(path))]:
                with self.subTest(args=args):
                    self.assertEqual(self.run_cli(*args, code=2)['error']['code'], 'io_error')
        self.assertFalse((self.root/'missing.md').exists())

    def test_closed_or_unavailable_stdin_is_an_io_error(self):
        initialize(self.root); add_task(self.root, '01.01', title='First')
        closed = io.StringIO(); closed.close()
        for stream in (None, closed):
            with mock.patch('sys.stdin',stream):
                self.assertEqual(self.run_cli('done','01.01','--message-file','-',code=2)['error']['code'], 'io_error')

    def test_duplicate_stored_definitions_are_invalid_data_not_creation_conflicts(self):
        initialize(self.root); add_task(self.root, '01.01', title='First')
        catalogue = self.root/'TASKS.md'
        catalogue.write_bytes(catalogue.read_bytes()*2)
        self.assertEqual(self.run_cli('status',code=2)['error']['code'], 'invalid_data')


if __name__ == '__main__': unittest.main()
