"""The public vocabulary has one canonical verb per responsibility, no aliases."""
from __future__ import annotations
import argparse
from contextlib import redirect_stderr, redirect_stdout
import inspect
import io
import json
import re
from pathlib import Path
from unittest import mock
from queuetie.cli import COMMANDS, build_parser, main
from queuetie import operations
from queuetie.errors import TaskError
from queuetie.operations import done_task, initialize, change_state
from queuetie.tracker import Tracker, empty_state
from test_product import ProductCase


class CommandTests(ProductCase):
    def test_exact_public_vocabulary_has_no_aliases_or_duplicate_parsers(self):
        commands = {'prerequisites', 'init', 'add', 'remove', 'edit', 'done', 'status', 'plan',
                    'select', 'defer', 'undefer', 'sync', 'check', 'compare', 'reopen', 'restore', 'note', 'next', 'providers', 'model', 'move', 'disposition',
                    'claim', 'renew', 'release', 'takeover', 'baseline', 'revision', 'read', 'watch', 'apply', 'rename', 'reorder'}
        parser = build_parser()
        action, = [a for a in parser._actions if isinstance(a, argparse._SubParsersAction)]
        self.assertEqual(set(action.choices), commands)
        self.assertEqual(set(COMMANDS), commands)
        self.assertEqual(len({id(p) for p in action.choices.values()}), len(commands))
        self.assertEqual({a.dest for a in action._choices_actions}, commands)
        self.assertEqual(len(set(COMMANDS.values())), len(commands))

    def test_unknown_verbs_are_ordinary_argument_errors_without_migration_hints(self):
        self.setup_tasks()
        for command in ('update', 'mutate', 'complete', 'list', 'next-task', 'ready',
                        'why', 'show', 'render', 'clear-current', 'not-a-command'):
            with self.subTest(command=command):
                before = self.files()
                error = self.cli(command, expected=2)
                self.assertIn("invalid choice: '" + command + "'", error.stderr)
                self.assertNotIn('retired', error.stderr)
                self.assertNotIn('instead', error.stderr)
                self.assertNotIn('migration', error.stderr)
                self.assertEqual('', error.stdout)
                self.assertEqual(before, self.files())

    def test_plan_forecast_ready_view_and_single_id_have_distinct_documented_shapes(self):
        self.setup_tasks()
        self.cli('edit', '01.02', '--requires', '01.01')
        before = self.files()
        forecast = json.loads(self.cli('plan', '--json').stdout)['data']
        ready = json.loads(self.cli('plan', '--ready', '--json').stdout)['data']
        self.assertEqual([r['tasks'] for r in forecast['forecast']], [['01.01'], ['01.02']])
        self.assertEqual([r['tasks'] for r in ready], [['01.01']])
        self.assertEqual(self.cli('plan', '--id').stdout.strip(), '01.01')
        self.assertEqual(len(json.loads(self.cli('plan', '--id', '--json').stdout)['data']['forecast']), 1)
        self.assertIn('01.01 — ready', self.cli('plan', '--ready').stdout)
        self.assertEqual(before, self.files())

    def test_status_unifies_reasoning_and_full_context_without_side_effects(self):
        self.setup_tasks()
        self.cli('edit', '01.02', '--requires', '01.01')
        before = self.files()
        data = json.loads(self.cli('status', '01.02', '--json').stdout)['data']
        self.assertEqual(data['status'], 'blocked')
        self.assertEqual(data['dependencies'][0]['task'], '01.01')
        context = json.loads(self.cli('status', '01.02', '--context', '--json').stdout)['data']
        self.assertEqual(context, Tracker(self.root).status('01.02', context=True))
        self.assertEqual(before, self.files())

    def test_select_clear_does_not_remove_or_complete_or_erase_history(self):
        self.setup_tasks()
        self.cli('select', '01.01')
        before = Tracker(self.root)
        catalogue = (self.root / 'TASKS.md').read_bytes()
        self.cli('select', '--clear')
        tracker = Tracker(self.root)
        self.assertIsNone(tracker.active())
        self.assertEqual(tracker.state['selections'], before.state['selections'])
        self.assertEqual((self.root / 'TASKS.md').read_bytes(), catalogue)
        self.assertEqual(len(tracker.tasks), 2)
        self.assertFalse(tracker.done)

    def test_invalid_mode_combinations_do_not_silently_ignore_flags(self):
        self.setup_tasks()
        cases = [('plan', '--ready', '--id'), ('plan', '--ready', '--next', '2'),
                 ('plan', '--id', '--next', '2'), ('plan', '--next', '0'),
                 ('status', '--context'), ('select',), ('select', '01.01', '--clear'),
                 ('select', '--clear', '--reason', 'Ignored'), ('sync', '--next', '0'),
                 ('edit', '01.01', '--done'), ('done', '01.01'),
                 ('done', '01.01', '--no-message', '-m', 'Conflict')]
        for args in cases:
            with self.subTest(args=args):
                before = self.files()
                self.cli(*args, expected=2)
                self.assertEqual(before, self.files())

    def test_sync_requires_init_and_cannot_act_as_a_second_initialization_verb(self):
        initialize(self.root)
        (self.root / 'task-state.json').unlink()
        before = self.files()
        self.cli('sync', expected=2)
        self.assertEqual(before, self.files())
        self.cli('init')
        self.cli('sync')
        self.cli('check', '--generated')

    def test_sync_only_reconciles_state_and_todo_never_invents_completion_notes(self):
        self.setup_tasks()
        change_state(self.root, 'select', ident='01.01')
        journal = (self.root / 'DONE.md').read_bytes()
        path = self.root / 'TASKS.md'
        path.write_text(path.read_text().replace('- [ ] **01.01', '- [x] **01.01'))
        catalogue = path.read_bytes()
        self.cli('sync', '--next', '1')
        self.assertIsNone(Tracker(self.root).active())
        self.assertEqual(path.read_bytes(), catalogue)
        self.assertEqual((self.root / 'DONE.md').read_bytes(), journal)
        self.cli('check', '--generated', '--next', '1')
        before = self.files()
        self.cli('sync', '--next', '1')
        self.assertEqual(before, self.files())

    def test_every_command_help_is_runnable_without_an_initialized_project(self):
        before = self.files()
        for command in COMMANDS:
            with self.subTest(command=command):
                self.assertIn('usage: queuetie ' + command, self.cli(command, '--help').stdout)
        self.assertEqual(before, self.files())

    def test_parser_has_no_custom_error_handling_or_subcommand_aliases(self):
        parser = build_parser()
        self.assertIsInstance(parser, argparse.ArgumentParser)
        commands, = [a for a in parser._actions if isinstance(a, argparse._SubParsersAction)]
        for subparser in commands.choices.values():
            self.assertIsInstance(subparser, argparse.ArgumentParser)
            self.assertFalse(subparser.allow_abbrev)
            # Conventional short flags and the explicit epoch/series selector
            # synonyms are the only multiple spellings. Verb aliases remain forbidden.
            for action in subparser._actions:
                if len(action.option_strings) > 1:
                    self.assertIn(action.option_strings, (['-h', '--help'], ['-m', '--message'],
                                                        ['--sequence', '--series', '--epoch']))
                    if '--epoch' in action.option_strings:
                        self.assertEqual(action.dest, 'sequence')

    def test_unknown_verbs_fail_before_discovery_or_any_project_access(self):
        target = self.root / 'must not be created'
        with mock.patch('queuetie.cli.discover_root') as discover, \
             mock.patch('queuetie.config.Config.load') as load, \
             mock.patch('queuetie.operations.state_lock') as lock:
            for command in ('update', 'mutate', 'complete', 'list', 'next-task', 'ready',
                            'why', 'show', 'render', 'clear-current', 'not-a-command'):
                for args in ([command, '--help'], ['--root', str(target), command, '--json']):
                    with self.subTest(args=args):
                        with redirect_stderr(io.StringIO()) as stderr, redirect_stdout(io.StringIO()) as stdout:
                            with self.assertRaises(SystemExit) as error:
                                main(args)
                        self.assertEqual(error.exception.code, 2)
                        self.assertIn('invalid choice', stderr.getvalue())
                        self.assertNotIn('retired', stderr.getvalue())
                        self.assertEqual(stdout.getvalue(), '')
            discover.assert_not_called()
            load.assert_not_called()
            lock.assert_not_called()
        self.assertFalse(target.exists())
        self.assertEqual(list(self.root.iterdir()), [])

    def test_old_option_spellings_are_unknown_and_cannot_change_files(self):
        self.setup_tasks()
        cases = [('done', '01.01', '--message', 'Valid', '--evidence-file', 'notes.md'),
                 ('done', '01.01', '--no-message', '--allow-empty-message')]
        cases.extend(('init', '--' + field, 'elsewhere')
                     for field in ('tasks', 'todo', 'done', 'state', 'policy'))
        for args in cases:
            with self.subTest(args=args):
                before = self.files()
                result = self.cli(*args, expected=2)
                self.assertIn('unrecognized arguments', result.stderr)
                self.assertNotIn('retired', result.stderr)
                self.assertEqual(before, self.files())

    def test_command_and_option_prefixes_are_not_aliases(self):
        self.setup_tasks()
        for args in [('sta', '01.01'), ('rem', '01.01'), ('edi', '01.01'),
                     ('init', '--tasks-f', 'OTHER.md'), ('status', '--cont'),
                     ('done', '01.01', '--message', 'Valid', '--no-mess'),
                     ('--roo', str(self.root), 'status')]:
            with self.subTest(args=args):
                before = self.files()
                self.cli(*args, expected=2)
                self.assertEqual(before, self.files())

    def test_removed_python_interfaces_are_absent_not_wrapped_or_aliased(self):
        for name in ('complete_task', 'mutate'):
            with self.subTest(name=name):
                self.assertFalse(hasattr(operations, name))
        for name in ('why', 'show', 'ready'):
            with self.subTest(name=name):
                self.assertFalse(hasattr(Tracker, name))
        parameters = inspect.signature(done_task).parameters
        self.assertNotIn('evidence_file', parameters)
        self.assertEqual(parameters['message_file'].kind, inspect.Parameter.KEYWORD_ONLY)
        self.assertEqual(len(inspect.signature(empty_state).parameters), 0)

    def test_done_api_uses_only_explicit_message_keywords(self):
        self.setup_tasks()
        path = self.root / 'message.md'
        path.write_text('API message file passed.\n')
        before = self.files()
        with self.assertRaises(TypeError):
            done_task(self.root, '01.01', path)
        with self.assertRaises(TypeError):
            done_task(self.root, '01.01', evidence_file=path)
        self.assertEqual(before, self.files())
        tracker = done_task(self.root, '01.01', message_file=path)
        self.assertTrue(tracker.tasks['01.01'].done)
        self.assertIn(path.read_text().strip(), (self.root / 'DONE.md').read_text())

    def test_change_state_accepts_only_current_operations_and_select_clear_mode(self):
        self.setup_tasks()
        change_state(self.root, 'select', ident='01.01')
        selections = Tracker(self.root).state['selections']
        for operation, kwargs in [('clear-current', {}), ('render', {}), ('update', {}),
                                  ('sync', {'clear': True}), ('select', {'clear': 'yes'}),
                                  ('select', {'clear': True, 'ident': '01.02'}),
                                  ('select', {'clear': True, 'reason': 'Not a selection'})]:
            with self.subTest(operation=operation, kwargs=kwargs):
                before = self.files()
                with self.assertRaises(TaskError):
                    change_state(self.root, operation, **kwargs)
                self.assertEqual(before, self.files())
        tracker = change_state(self.root, 'select', clear=True)
        self.assertIsNone(tracker.active())
        self.assertEqual(tracker.state['selections'], selections)
        self.assertEqual(len(tracker.tasks), 2)
        self.assertFalse(tracker.done)
        before = self.files()
        change_state(self.root, 'select', clear=True)
        self.assertEqual(before, self.files())

    def test_generated_guidance_uses_current_commands_only(self):
        self.setup_tasks()
        catalogue = (self.root / 'TASKS.md').read_text()
        todo = (self.root / 'TODO.md').read_text()
        self.assertIn('queuetie add', catalogue)
        self.assertIn('queuetie edit', catalogue)
        self.assertIn('queuetie done', catalogue)
        self.assertIn('queuetie sync', todo)
        self.assertIn('queuetie status ID', todo)
        for command in ('update', 'mutate', 'complete', 'list', 'next-task', 'ready',
                        'why', 'show', 'render', 'clear-current'):
            with self.subTest(command=command):
                self.assertNotIn('queuetie ' + command, catalogue + todo)

    def test_source_and_maintained_docs_do_not_ship_compatibility_dispatch(self):
        root = Path(__file__).resolve().parents[1]
        cli = (root / 'src/queuetie/cli.py').read_text()
        for token in ('CommandParser', 'migrations', 'was retired', "'clear-current'",
                      'complete_task', 'evidence_file', '.why(', '.show('):
            self.assertNotIn(token, cli)
        # Retained regressions and migration history are not compatibility
        # dispatch. Check executable interfaces, not whether those files exist.
        operations = (root / 'src/queuetie/operations.py').read_text()
        for retired in ('complete_task', 'mutate'):
            self.assertNotIn('def ' + retired + '(', operations)
        migration = (root / 'docs/MIGRATION.md').read_text()
        self.assertIn('queuetie done ID --message-file PATH', migration)
        self.assertIn('No compatibility command is silently dispatched.',
                      ' '.join(migration.split()))
        # Historical fixture prose is deliberately not rewritten as product guidance.
        for path in [root / 'README.md', root / 'CHANGELOG.md', *(root / 'docs').glob('*.md')]:
            text = path.read_text()
            if path.name == 'MIGRATION.md':
                # Historical prose must name retired spellings to explain their
                # replacement. Its executable examples still use current verbs.
                examples = re.findall(r'```(?:bash|sh)\n(.*?)```', text, re.S)
                self.assertTrue(examples, 'migration guide has executable examples')
                text = '\n'.join(examples)
            for token in ('--evidence-file', '--allow-empty-message', '`clear-current`',
                          'queuetie complete', 'queuetie mutate', 'queuetie update'):
                with self.subTest(path=path.name, token=token):
                    self.assertNotIn(token, text)
