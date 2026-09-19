"""The public vocabulary has one canonical verb per responsibility, no aliases."""
from __future__ import annotations
import argparse
import json
from queuetie.cli import COMMANDS, build_parser
from queuetie.operations import initialize, mutate
from queuetie.tracker import Tracker
from test_product import ProductCase


class CommandTests(ProductCase):
    def test_exact_public_vocabulary_has_no_aliases_or_duplicate_parsers(self):
        commands = {'init', 'add', 'remove', 'edit', 'done', 'status', 'plan',
                    'select', 'defer', 'undefer', 'sync', 'check', 'compare'}
        parser = build_parser()
        action, = [a for a in parser._actions if isinstance(a, argparse._SubParsersAction)]
        self.assertEqual(set(action.choices), commands)
        self.assertEqual(set(COMMANDS), commands)
        self.assertEqual(len({id(p) for p in action.choices.values()}), len(commands))
        self.assertEqual({a.dest for a in action._choices_actions}, commands)
        self.assertEqual(len(set(COMMANDS.values())), len(commands))

    def test_retired_verbs_are_rejected_with_migration_hints_and_no_writes(self):
        self.setup_tasks()
        for old, replacement in {'update': 'edit', 'mutate': 'edit', 'complete': 'done',
                                 'list': 'plan', 'next': 'plan --id', 'ready': 'plan --ready',
                                 'why': 'status', 'show': 'status', 'render': 'sync',
                                 'clear-current': 'select --clear'}.items():
            with self.subTest(old=old):
                before = self.files()
                error = self.cli(old, expected=2)
                self.assertIn('was retired', error.stderr)
                self.assertIn('queuetie ' + replacement, error.stderr)
                self.assertEqual(before, self.files())

    def test_plan_forecast_ready_view_and_single_id_have_distinct_documented_shapes(self):
        self.setup_tasks()
        self.cli('edit', '01.02', '--requires', '01.01')
        before = self.files()
        forecast = json.loads(self.cli('plan', '--json').stdout)
        ready = json.loads(self.cli('plan', '--ready', '--json').stdout)
        self.assertEqual([r['tasks'] for r in forecast['forecast']], [['01.01'], ['01.02']])
        self.assertEqual([r['tasks'] for r in ready], [['01.01']])
        self.assertEqual(self.cli('plan', '--id').stdout.strip(), '01.01')
        self.assertEqual(len(json.loads(self.cli('plan', '--id', '--json').stdout)['forecast']), 1)
        self.assertIn('01.01 — ready', self.cli('plan', '--ready').stdout)
        self.assertEqual(before, self.files())

    def test_status_unifies_reasoning_and_full_context_without_side_effects(self):
        self.setup_tasks()
        self.cli('edit', '01.02', '--requires', '01.01')
        before = self.files()
        data = json.loads(self.cli('status', '01.02', '--json').stdout)
        self.assertEqual(data['status'], 'blocked')
        self.assertEqual(data['dependencies'][0]['task'], '01.01')
        context = json.loads(self.cli('status', '01.02', '--context', '--json').stdout)
        self.assertEqual(context, Tracker(self.root).show('01.02'))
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
        mutate(self.root, 'select', ident='01.01')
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
