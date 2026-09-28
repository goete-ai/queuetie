"""The public move verb: exact intent, real envelope and complete safe reports."""
from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from queuetie import move_tasks
from queuetie.cli import main, build_parser, COMMANDS
from queuetie.operations import edit_task, add_task, change_state, done_task
from queuetie.sequence_ops import change_sequence
from queuetie.sequence_transfer_operations import transfer_tasks
from queuetie.tracker import Tracker
from queuetie.validation import check_project
from sequence_move_support import MoveCase, invoke, inline
from sequence_transfer_support import create, move, fresh, managed, forbid_providers
from sequence_transfer_composition_support import rich, withdrawal


class MoveCLITests(MoveCase):
    def test_alias_move_uses_the_shared_proposal_and_preserves_definitions(self):
        request = move()
        saved = managed(self.root)
        with forbid_providers():
            _, internal = transfer_tasks(self.root, request, dry_run=True)
            report = self.call(*inline(request), '--dry-run')
        for key, value in internal.items():
            self.assertEqual(report[key], value, key)
        self.assertEqual(managed(self.root), saved)
        self.assertEqual(report['tasks'], ['01.02'])
        self.assertTrue(report['can_apply'])
        result = self.call(*inline(request), '--expected-revision', report['revision'])
        tracker = Tracker(self.root)
        self.assertEqual(tracker.sequences['alpha'].items, ('01.01', '01.03'))
        self.assertEqual(tracker.sequences['beta'].items, ('01.02', '02.01'))
        for ident, task in self.before.tasks.items():
            self.assertEqual(task.body, tracker.tasks[ident].body)
            self.assertEqual(task.metadata, tracker.tasks[ident].metadata)
        self.assertFalse(result['completion_evidence'])
        self.assertTrue(result['done_preserved'])
        self.assertEqual(tracker.config.done.read_bytes(), saved[tracker.config.names['done']][0])
        check_project(tracker, generated=True, strict_evidence=True)

    def test_ordered_batch_across_sources_includes_an_unsequenced_item(self):
        request = fresh(self.before, ['02.01', '01.03', '01.04', '01.02'], 'alpha', 0)
        result = self.call(*inline(request))
        tracker = Tracker(self.root)
        self.assertEqual(result['tasks'], request['targets'])
        self.assertEqual(tracker.sequences['alpha'].items, ('02.01', '01.03', '01.04', '01.02', '01.01'))
        self.assertEqual(tracker.sequences['beta'].items, ())
        self.assertEqual(result['memberships']['01.04']['before'], None)

    def test_reorder_interprets_index_after_removing_the_complete_batch(self):
        result = self.call(*inline(fresh(self.before, ['01.01', '01.02'], 'alpha', 1)))
        self.assertEqual(result['sequences']['alpha']['after'], ['01.03', '01.01', '01.02'])
        self.assertEqual(Tracker(self.root).sequences['alpha'].items, ('01.03', '01.01', '01.02'))

    def test_detach_and_fresh_attach_do_not_restore_an_old_position(self):
        result = self.call(*inline(fresh(self.before, ['01.02'], None, None)))
        self.assertIsNone(result['memberships']['01.02']['after'])
        tracker = Tracker(self.root)
        self.assertEqual(tracker.tasks['01.02'].disposition, 'planned')
        self.call(*inline(fresh(tracker, ['01.02'], 'empty', 0)))
        self.assertEqual(Tracker(self.root).sequences['empty'].items, ('01.02',))

    def test_noop_never_upgrades_repairs_or_reserves_a_key(self):
        (self.root / 'TODO.md').write_text('Deliberately stale generated view.\n')
        (self.root / '.task-state.lock').unlink()
        saved = managed(self.root)
        request = fresh(self.before, ['01.02'], 'alpha', 1, key='no-op')
        for flags in (['--dry-run'], []):
            result = self.call(*inline(request), *flags)
            self.assertFalse(result['changed'])
            self.assertFalse(result['already_applied'])
            self.assertEqual(result['files'], [])
            self.assertIsNone(result['operation_id'])
            self.assertEqual(saved, managed(self.root))
            self.assertFalse((self.root / '.task-state.lock').exists())

    def test_exact_retry_keeps_memberships_and_receipt_context_without_writes(self):
        request = move()
        preview = self.call(*inline(request), '--dry-run')
        first = self.call(*inline(request), '--expected-revision', preview['revision'])
        saved = managed(self.root)
        for flags in ([], ['--dry-run']):
            repeated = self.call(*inline(request), '--expected-revision', preview['revision'], *flags)
            self.assertTrue(repeated['already_applied'])
            self.assertFalse(repeated['changed'])
            self.assertEqual(repeated['operation_id'], first['operation_id'])
            self.assertEqual(repeated['memberships'], first['memberships'])
            self.assertEqual(repeated['associated_actions'], first['associated_actions'])
            self.assertEqual(repeated['effects_basis'], 'retained_receipt')
            self.assertEqual(repeated['gate_effects'], {})
            self.assertEqual(saved, managed(self.root))

    def test_same_key_different_intent_conflicts_without_publication(self):
        self.call(*inline(move()))
        saved = managed(self.root)
        error = self.call(*inline(move(reason='A different retained intent')), code=2)
        self.assertEqual(error['code'], 'conflict')
        self.assertEqual(saved, managed(self.root))

    def test_covered_edit_invalidates_a_review_but_independent_edits_survive(self):
        request = move()
        preview = self.call(*inline(request), '--dry-run')
        edit_task(self.root, '09.02', changes={'description': 'Independent edit must survive.'})
        self.call(*inline(request), '--expected-revision', preview['revision'])
        self.assertEqual(Tracker(self.root).tasks['09.02'].description, 'Independent edit must survive.')
        tracker = Tracker(self.root)
        request = fresh(tracker, ['01.02'], 'empty', 0)
        preview = self.call(*inline(request), '--dry-run')
        edit_task(self.root, '01.02', changes={'description': 'Covered edit.'})
        saved = managed(self.root)
        error = self.call(*inline(request), '--expected-revision', preview['revision'], code=2)
        self.assertEqual(error['code'], 'conflict')
        self.assertEqual(error['details']['reason'], 'stale_revision')
        self.assertEqual(saved, managed(self.root))

    def test_explicit_sources_are_not_inferred_from_current_destination(self):
        request = move(request_id=None)
        self.call(*inline(request))
        saved = managed(self.root)
        error = self.call(*inline(request), code=2)
        self.assertEqual(error['code'], 'conflict')
        self.assertEqual(error['details']['reason'], 'stale_source')
        self.assertEqual(saved, managed(self.root))

    def test_unknown_identity_gate_target_and_bad_batch_are_typed(self):
        add_task(self.root, 'G01.1', title='Group gate')
        for request, code in [
            (move(targets=['99.99'], source={'99.99': None}), 'unknown_identity'),
            (move(destination='absent'), 'unknown_identity'),
            (dict(targets=['G01.1'], source={'G01.1': None}, destination=None, position=None), 'conflict'),
            (move(targets=['01.02', 'alias-01.02']), 'invalid_arguments'),
        ]:
            with self.subTest(request=request):
                saved = managed(self.root)
                self.assertEqual(self.call(*inline(request), code=2)['code'], code)
                self.assertEqual(saved, managed(self.root))

    def test_compound_file_preview_application_and_retry_preserve_all_native_history(self):
        with tempfile.TemporaryDirectory(prefix='qt move compound ') as directory:
            self.root = Path(directory)
            before = rich(self.root, custom=True)
            history = deepcopy(before.state)
            journal = before.config.done.read_bytes()
            incomplete = withdrawal(before, consent=False)
            path = self.request_file(incomplete)
            saved = managed(self.root)
            report = self.call('--request-file', path, '--dry-run')
            self.assertFalse(report['can_apply'])
            self.assertIn('G01.1', report['gate_effects'])
            self.assertTrue(report['catalogue_diff'])
            self.assertEqual(saved, managed(self.root))
            refused = self.call('--request-file', path, code=2)
            self.assertEqual(refused['code'], 'conflict')
            self.assertEqual(refused['details']['missing_actions'], report['missing_actions'])
            self.assertEqual(saved, managed(self.root))
            request = withdrawal(before)
            path = self.request_file(request)
            preview = self.call('--request-file', path, '--dry-run')
            self.assertEqual(preview['associated_actions'], request['actions'])
            result = self.call('--request-file', path, '--expected-revision', preview['revision'])
            tracker = Tracker(self.root)
            self.assertEqual(tracker.config.done.read_bytes(), journal)
            self.assertEqual(tracker.state['completions'], history['completions'])
            self.assertEqual(tracker.state['selections'], history['selections'])
            self.assertIsNone(tracker.state['current'])
            self.assertNotIn('03.01', tracker.state['deferrals'])
            self.assertEqual(tracker.state['deferrals']['09.02'], history['deferrals']['09.02'])
            self.assertEqual(tracker.tasks['01.01'].disposition, 'unplanned')
            self.assertEqual(tracker.tasks['03.01'].disposition, 'unplanned')
            saved = managed(self.root)
            repeated = self.call('--request-file', path)
            self.assertEqual(repeated['operation_id'], result['operation_id'])
            self.assertEqual(repeated['gate_effects'], result['action_context']['acknowledge_gates'])
            self.assertEqual(repeated['effects_basis'], 'retained_receipt')
            self.assertEqual(saved, managed(self.root))
            check_project(tracker, generated=True, strict_evidence=True)

    def test_inline_gate_consent_is_exact_not_automatic_or_ignored(self):
        add_task(self.root, 'G01.1', title='Source gate')
        change_sequence(self.root, 'edit', 'alpha', items=['01.01', '01.02', '01.03', 'G01.1'])
        request = move(request_id=None)
        preview = self.call(*inline(request), '--dry-run')
        self.assertEqual(preview['missing_actions']['acknowledge_gates'], ['G01.1'])
        self.assertFalse(preview['can_apply'])
        request['actions'] = preview['required_actions']
        result = self.call(*inline(request))
        self.assertTrue(result['changed'])
        self.assertEqual(result['associated_actions']['acknowledge_gates'], ['G01.1'])
        self.assertFalse(Tracker(self.root).tasks['G01.1'].done)

    def test_human_preview_and_apply_escape_all_unsafe_text_without_hiding_effects(self):
        request = move(reason='Look\x1b[31m\r\n\u202eKEEP café')
        for flags in (['--dry-run'], []):
            code, out, err = invoke(self.root, *inline(request), *flags, json_mode=False)
            self.assertEqual(code, 0, err)
            self.assertEqual(err, '')
            for control in ('\x1b', '\r', '\u202e'):
                self.assertNotIn(control, out)
            self.assertIn('\\u001b', out)
            self.assertIn('\\u202e', out)
            for heading in ('Explicit request:', 'Membership before and after:', 'Sequence generations:',
                            'Gate acceptance effects:', 'Explicitly approved companion actions:'):
                self.assertIn(heading, out)

    def test_legacy_sequence_authoring_and_advisory_plan_stay_separate(self):
        saved = managed(self.root)
        code, out, err = invoke(self.root, '01.02', '--sequence', 'alpha', json_mode=True)
        self.assertEqual(code, 2)
        self.assertEqual(saved, managed(self.root))
        change_sequence(self.root, 'add', 'legacy', title='Still supported', items=[])
        change_sequence(self.root, 'edit', 'legacy', items=['02.02'])
        change_sequence(self.root, 'remove', 'legacy')
        self.assertIn('02.02', Tracker(self.root).tasks)
        with redirect_stdout(io.StringIO()) as out:
            self.assertEqual(main(['--root', str(self.root), 'plan', '--id']), 0)
        self.assertEqual(out.getvalue(), '09.01\n')


# Each malformed mode is independently discovered and cannot read a pipe/project.
INVALID_MODES = {
    'no_request': [],
    'no_source': ['01.01', '--detach'],
    'no_destination': ['01.01', '--source', '01.01=none'],
    'to_without_index': ['01.01', '--source', '01.01=none', '--to', 'alpha'],
    'negative_index': ['01.01', '--source', '01.01=none', '--to', 'alpha', '--position', '-1'],
    'detach_with_index': ['01.01', '--source', '01.01=none', '--detach', '--position', '0'],
    'both_destinations': ['01.01', '--source', '01.01=none', '--detach', '--to', 'alpha'],
    'bad_source': ['01.01', '--source', '01.01=alpha', '--detach'],
    'missing_source_id': ['01.01', '--source', '=alpha:0', '--detach'],
    'repeated_source': ['01.01', '--source', '01.01=none', '--source', '01.01=none', '--detach'],
    'source_negative': ['01.01', '--source', '01.01=alpha:-1', '--detach'],
    'source_unicode_index': ['01.01', '--source', '01.01=alpha:١', '--detach'],
    'unknown_flag': ['--not-an-option'],
    'editor': ['--request-file', '-', '--editor'],
    'model_option': ['--request-file', '-', '--resolve-model'],
    'file_and_targets': ['01.01', '--request-file', '-'],
    'file_and_destination': ['--request-file', '-', '--to', 'alpha'],
    'file_and_detach': ['--request-file', '-', '--detach'],
    'file_and_index': ['--request-file', '-', '--position', '0'],
    'file_and_source': ['--request-file', '-', '--source', '01.01=none'],
    'file_and_reason': ['--request-file', '-', '--reason', 'Not silently ignored'],
    'file_and_key': ['--request-file', '-', '--request-id', 'key'],
    'file_and_action': ['--request-file', '-', '--reopen', '01.01'],
    'file_and_optional': ['--request-file', '-', '--include-optional'],
    'duplicate_file': ['--request-file', '-', '--request-file', '-'],
    'duplicate_revision': ['--request-file', '-', '--expected-revision', 'a'*64, '--expected-revision', 'a'*64],
    'bad_revision': ['--request-file', '-', '--expected-revision', 'not-a-token'],
    'duplicate_reason': ['01.01', '--source', '01.01=none', '--detach', '--reason', 'first', '--reason', 'second'],
    'abbreviated_flag': ['--request-fi', '-'],
}


class MoveUsageTests(unittest.TestCase):
    def test_help_is_static_and_the_vocabulary_has_only_one_new_verb(self):
        with mock.patch('queuetie.config.Config.load', side_effect=AssertionError('project access')), \
             mock.patch('queuetie.cli.discover_root', side_effect=AssertionError('discovery')), \
             forbid_providers():
            code, out, err = invoke('/unused', '--help')
        self.assertEqual(code, 0)
        self.assertEqual(err, '')
        for word in ('--source', '--position', '--request-file', '--expected-revision', '--dry-run', 'No editor'):
            self.assertIn(word, out)
        self.assertIn('move', COMMANDS)
        self.assertNotIn('transfer', COMMANDS)
        self.assertNotIn('attach', COMMANDS)


def _usage_case(arguments):
    def test(self):
        with mock.patch('queuetie.config.Config.load', side_effect=AssertionError('project access')), \
             mock.patch('queuetie.cli.discover_root', side_effect=AssertionError('discovery')), \
             mock.patch('queuetie.text_input.acquire_text', side_effect=AssertionError('read')), \
             forbid_providers():
            code, out, err = invoke('/unused', *arguments)
        self.assertEqual(code, 2, out + err)
        self.assertEqual(out, '')
        row = json.loads(err)
        self.assertEqual(row['command'], 'move')
        self.assertEqual(row['error']['code'], 'invalid_arguments')
    return test


for _name, _arguments in INVALID_MODES.items():
    setattr(MoveUsageTests, 'test_invalid_mode_' + _name, _usage_case(_arguments))
