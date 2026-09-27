"""Native strict automation, explicit aliases and full roadmap projection contracts."""
from __future__ import annotations
from contextlib import redirect_stdout, redirect_stderr
import io
import json
import os
import sys
from pathlib import Path
import tempfile
import unittest
from unittest import mock
from queuetie.cli import main
from queuetie.config import Config
from queuetie.errors import TaskError
from queuetie.operations import initialize, add_task, edit_task, done_task, change_state
from queuetie.sequence_ops import change_sequence
from queuetie.lifecycle import reopen_task, restore_task
from queuetie.removal import remove_tasks
from queuetie.notes import note_task
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker
from queuetie.validation import check_project
from queuetie.views import MARKER


class NativeCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='native queuetie ')
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def cli(self, *args, code=0, json_mode=True):
        with redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err:
            try:
                actual = main(['--root', str(self.root), *args, *(['--json'] if json_mode else [])])
            except SystemExit as e:
                actual = e.code
        self.assertEqual(actual, code, out.getvalue() + err.getvalue())
        self.assertEqual(err.getvalue() if code == 0 else out.getvalue(), '')
        if not json_mode:
            return out.getvalue() if code == 0 else err.getvalue()
        value = json.loads(out.getvalue() if code == 0 else err.getvalue())
        return value['data'] if code == 0 else value['error']

    def files(self):
        return {str(p.relative_to(self.root)): (p.read_bytes(), p.stat().st_mtime_ns)
                for p in self.root.rglob('*') if p.is_file() and p.name != '.task-state.lock'}

    def views(self, extra=''):
        (self.root/'queuetie.toml').write_text('schema=1\n[files]\ntodo=".queuetie/QUEUE.md"\n'
            'done="COMPLETIONS.md"\n[views]\npending="TODO.md"\ncompleted="DONE.md"\n'
            'deferred="DEFERRED.md"\n' + extra)
        initialize(self.root, optional_groups=['90'])

    def add(self, ident='01.01', **kw):
        return add_task(self.root, ident, title=kw.pop('title', 'Task ' + ident), **kw)

    def checked(self):
        return check_project(Tracker(self.root), generated=True, strict_evidence=True)


class StrictSelectionTests(NativeCase):
    def test_declared_sequence_and_member_order_not_numeric_or_priority(self):
        initialize(self.root)
        for ident in ('01.01', '22.04', '22.06', '21.01'):
            self.add(ident, priority=0 if ident == '01.01' else 100)
        change_sequence(self.root, 'add', 'first', title='First', items=['22.06', '22.04'])
        change_sequence(self.root, 'add', 'second', title='Second', items=['21.01'])
        for expected in ('22.06', '22.04', '21.01', '01.01'):
            before = self.files()
            self.assertEqual(self.cli('next', '--id', json_mode=False), expected + '\n')
            self.assertEqual(before, self.files())
            done_task(self.root, expected, message='Verified')
        self.assertEqual(self.cli('next', '--id', json_mode=False), 'no_task\n')
        self.assertEqual(self.cli('next')['selection_status'], 'complete')

    def test_blocked_first_does_not_skip_to_ready_later_task_or_report_finished(self):
        initialize(self.root); self.add('01.01'); self.add('02.01', requires=['01.01'])
        change_sequence(self.root, 'add', 'delivery', title='Order', items=['02.01'])
        before = self.files()
        err = self.cli('next', '--id', code=2)
        self.assertEqual(err['details']['selection_status'], 'blocked')
        self.assertEqual(err['details']['task'], '02.01')
        self.assertEqual(before, self.files())
        self.assertEqual(self.cli('plan', '--id', json_mode=False), '01.01\n')

    def test_deferred_first_is_not_a_native_recommendation_fallback(self):
        initialize(self.root); self.add()
        change_state(self.root, 'defer', ident='01.01', reason='Wait')
        err = self.cli('next', '--id', code=2)
        self.assertEqual(err['details']['selection_status'], 'deferred')
        self.assertTrue(Tracker(self.root).plan(1)['forecast'][0]['fallback'])
        change_state(self.root, 'undefer', ident='01.01')
        self.assertEqual(self.cli('next')['task'], '01.01')

    def test_optional_groups_require_explicit_inclusion_and_do_not_gate_complete(self):
        initialize(self.root, optional_groups=['90']); self.add('90.01')
        self.assertEqual(self.cli('next', '--id', json_mode=False), 'no_task\n')
        self.assertEqual(self.cli('next', '--include-optional')['task'], '90.01')
        change_state(self.root, 'defer', ident='90.01', reason='Separately authorized', include_optional=True)
        self.assertEqual(self.cli('next', '--include-optional', code=2)['details']['selection_status'], 'deferred')
        self.assertEqual(self.cli('next')['selection_status'], 'complete')

    def test_joint_unit_deferral_and_completed_member(self):
        initialize(self.root); self.add('01.01', unit='joint'); self.add('01.02', unit='joint')
        change_state(self.root, 'defer', ident='01.02', reason='Waiting')
        self.assertEqual(self.cli('next', code=2)['details']['task'], '01.01')
        change_state(self.root, 'undefer', ident='01.02')
        done_task(self.root, '01.01', message='One member done')
        self.assertEqual(self.cli('next')['task'], '01.02')

    def test_later_active_selection_requires_explicit_resolution(self):
        initialize(self.root); self.add('01.01'); self.add('01.02')
        change_state(self.root, 'select', ident='01.02', reason='Independent work')
        self.assertEqual(self.cli('next', code=2)['details']['selection_status'], 'other-active')
        change_state(self.root, 'select', clear=True)
        change_state(self.root, 'select', ident='01.01')
        self.assertEqual(self.cli('next')['status'], 'active')

    def test_expired_date_deferral_is_selectable_without_mutation(self):
        initialize(self.root); self.add()
        change_state(self.root, 'defer', ident='01.01', reason='Past wait', until='2000-01-01')
        before = self.files()
        self.assertEqual(self.cli('next')['task'], '01.01')
        self.assertEqual(before, self.files())

    def test_context_supplies_native_sequence_name_scope_and_gate(self):
        self.views(); self.add(description='Individual scope.', aliases=['legacy'])
        self.add('G01.1', description='Integration requirements.')
        change_sequence(self.root, 'add', 'delivery', title='Delivery',
                        description='Shared scope.', items=['01.01', 'G01.1'])
        context = self.cli('status', 'legacy', '--context')['sequence_context']
        self.assertEqual(context, {'sequence': 'delivery', 'title': 'Delivery',
            'description': 'Shared scope.', 'items': ['01.01', 'G01.1'],
            'gate': {'task': 'G01.1', 'description': 'Integration requirements.', 'closed': False, 'model_override': None,
                     'disposition': 'planned', 'planning_decision': None}})
        self.add('02.01')
        self.assertIsNone(self.cli('status', '02.01', '--context')['sequence_context'])

    def test_real_process_native_workflow_matches_installed_scenario(self):
        from native_workflow_scenario import run_scenario
        source = Path(__file__).resolve().parents[1]
        report = run_scenario([sys.executable, '-P', '-B', '-m', 'queuetie'],
                              self.root/'subprocess acceptance',
                              env=dict(os.environ, PYTHONPATH=str(source/'src'), PYTHONNOUSERSITE='1'))
        self.assertTrue(report['passed'])
        self.assertTrue(report['exact_retry_preserved_journal'])

    def test_invalid_next_flags_are_rejected_before_discovery(self):
        for args in (('next', '--ready'), ('next', '01.01'), ('next', '--next', '3')):
            self.assertEqual(self.cli(*args, code=2)['code'], 'invalid_arguments')
        self.assertEqual(self.files(), {})


class AliasTests(NativeCase):
    def test_alias_is_explicit_not_title_parsing_and_survives_title_edit(self):
        initialize(self.root); self.add(title='OLD-1 misleading title', aliases=['LEGACY-1', 'Former.1'])
        self.assertEqual(self.cli('status', 'LEGACY-1')['task'], '01.01')
        self.cli('status', 'OLD-1', code=2)
        self.cli('edit', 'LEGACY-1', '--title', 'Renamed')
        self.assertEqual(self.cli('status', 'Former.1')['title'], 'Renamed')
        self.assertEqual(self.cli('next', '--id', json_mode=False), '01.01\n')
        self.cli('edit', 'LEGACY-1', '--aliases')
        self.cli('status', 'LEGACY-1', code=2)

    def test_alias_validation_rejects_ambiguous_tokens_before_publication(self):
        initialize(self.root); before = self.files()
        for values in (['same', 'same'], ['no_task'], ['01.01'], ['G01'], ['bad token'],
                       ['*'], ['-flag'], ['café'], [''], 'token', [1], ['x\0y']):
            with self.subTest(values=values), self.assertRaises(TaskError):
                self.add(aliases=values)
            self.assertEqual(before, self.files())

    def test_duplicate_live_or_archived_alias_rejected(self):
        initialize(self.root); self.add(aliases=['legacy'])
        for retired in (False, True):
            if retired:
                remove_tasks(self.root, ['legacy'])
            before = self.files()
            with self.assertRaisesRegex(TaskError, 'duplicate alias'):
                self.add('01.02', aliases=['legacy'])
            self.assertEqual(before, self.files())
        self.assertEqual(self.cli('status', 'legacy')['state'], 'removed')
        restore_task(self.root, 'legacy')
        self.assertEqual(self.cli('status', 'legacy')['state'], 'pending')

    def test_alias_lifecycle_notes_and_exact_retry_use_canonical_records(self):
        self.views(); self.add(aliases=['legacy'])
        self.cli('select', 'legacy')
        self.cli('note', 'legacy', '-m', 'Observation', '--request-id', 'observe')
        self.cli('note', '01.01', '-m', 'Observation', '--request-id', 'observe')
        self.cli('done', 'legacy', '-m', 'Evidence')
        before = self.files()
        self.cli('done', '01.01', '-m', 'Evidence')
        self.assertEqual(before, self.files())
        self.cli('reopen', 'legacy', '--reason', 'Correction')
        self.cli('done', 'legacy', '-m', 'New evidence')
        self.assertEqual(self.cli('status', 'legacy', '--history')['task'], '01.01')
        self.cli('remove', 'legacy', '--allow-done')
        self.cli('restore', 'legacy')
        self.assertEqual(self.cli('status', 'legacy')['task'], '01.01')
        self.checked()

    def test_dependencies_sequence_members_and_parent_store_canonical_ids(self):
        initialize(self.root); self.add(aliases=['first'])
        self.cli('add', '01.02', '--title', 'Second', '--requires', 'first', '--aliases', 'second')
        self.assertEqual(Tracker(self.root).tasks['01.02'].metadata['requires'], ['01.01'])
        self.cli('add', '--sequence', 'delivery', '--title', 'Delivery', '--items', 'first', 'second')
        self.assertEqual(Tracker(self.root).sequences['delivery'].items, ('01.01', '01.02'))
        self.cli('add', '--parent', 'first', '--title', 'Subtask')
        self.assertIn('01.01.01', Tracker(self.root).tasks)
        self.assertEqual(self.cli('status', 'second', '--dependencies')['task'], '01.02')
        self.assertEqual(self.cli('status', 'first', '--context')['task'], '01.01')

    def test_duplicate_operands_through_alias_fail_as_one_request(self):
        initialize(self.root); self.add(aliases=['first']); before = self.files()
        for args in (('edit', 'first', '--also', '01.01', '--priority', '2'),
                     ('remove', 'first', '01.01')):
            self.cli(*args, code=2)
            self.assertEqual(before, self.files())

    def test_dry_run_alias_metadata_and_completion_leave_all_bytes_and_times(self):
        self.views(); self.add(aliases=['first']); before = self.files()
        report = self.cli('edit', 'first', '--aliases', 'renamed', '--dry-run')
        self.assertIn('aliases', report['fields']['01.01'])
        self.cli('done', 'first', '-m', 'Preview evidence', '--dry-run')
        self.assertEqual(before, self.files())

    def test_alias_editor_revision_binds_original_identity(self):
        from queuetie.authoring import EditorRevision, _signature
        initialize(self.root); self.add(aliases=['first']); self.add('01.02')
        original = Tracker(self.root)
        rev = EditorRevision(original.root, 'done', 'first', False, original.config.raw,
                             original.policy_bytes, _signature(original, 'first', False))
        edit_task(self.root, '01.01', changes={'aliases': []})
        edit_task(self.root, '01.02', changes={'aliases': ['first']})
        before = self.files()
        with self.assertRaisesRegex(TaskError, 'changed during editor'):
            done_task(self.root, 'first', message='Stale editor', expected_revision=rev)
        self.assertEqual(before, self.files())

    def test_alias_completion_receipt_recovers_under_exact_identity(self):
        self.views(); self.add(aliases=['first'])
        def fail(path, text):
            if path.name == 'COMPLETIONS.md':
                raise OSError('injected journal publication interruption')
            atomic_write(path, text)
        with mock.patch('queuetie.operations.atomic_write', side_effect=fail):
            with self.assertRaises(OSError):
                done_task(self.root, 'first', message='Evidence')
        self.cli('next', code=2)
        done_task(self.root, 'first', message='Evidence')
        self.assertEqual(self.checked()['journal']['managed_records'], 1)

    def test_alias_removal_and_restore_receipts_are_retryable(self):
        self.views(); self.add(aliases=['first'])
        def fail(path, text):
            if path.name == 'TASKS.md':
                raise OSError('injected catalogue interruption')
            atomic_write(path, text)
        for op in ('remove', 'restore'):
            with mock.patch('queuetie.operations.atomic_write', side_effect=fail):
                self.cli(op, 'first', code=2)
            self.cli(op, 'first')
            self.checked()


class RoadmapViewTests(NativeCase):
    def test_default_configuration_keeps_existing_files_and_no_full_views(self):
        initialize(self.root); self.add(); self.cli('sync'); self.checked()
        self.assertFalse((self.root/'DEFERRED.md').exists())
        self.assertEqual(Config.load(self.root).views, {})
        self.assertEqual(len(Config.load(self.root).managed_paths()), 6)

    def test_full_contract_and_commentary_with_configured_titles_and_intro(self):
        (self.root/'POLICY.md').write_text('Project-only policy.\n')
        self.views('pending_title="Roadmap"\npending_intro_file="POLICY.md"\n'
                   'preamble="Historical imports are not fresh verification."\n')
        body = 'Retain table:\n\n| Input | Result |\n| --- | --- |\n| café | kept |\n\n- Nested requirement.'
        self.add(description=body); self.add('G01.1', description='The full gate contract.')
        change_sequence(self.root, 'add', 'delivery', title='Epoch heading', description='The full epoch description.', items=['01.01', 'G01.1'])
        pending = (self.root/'TODO.md').read_text()
        self.assertIn('# Roadmap', pending); self.assertIn('Project-only policy.', pending)
        self.assertIn(body, pending); self.assertIn('The full epoch description.', pending)
        done_task(self.root, '01.01', message='Task evidence: **accepted**.')
        done_task(self.root, 'delivery', message='Gate evidence: **accepted**.', sequence=True)
        completed = (self.root/'DONE.md').read_text()
        for text in (body, 'The full epoch description.', 'The full gate contract.',
                     'Task evidence: **accepted**.', 'Gate evidence: **accepted**.'):
            self.assertIn(text, completed)
        self.checked()

    def test_deferred_view_includes_waits_and_excluded_optional_not_completed(self):
        self.views(); self.add(); self.add('90.01')
        change_state(self.root, 'defer', ident='01.01', reason='Wait')
        deferred = (self.root/'DEFERRED.md').read_text()
        self.assertIn('01.01 —', deferred); self.assertIn('90.01 —', deferred)
        self.assertNotIn('01.01 —', (self.root/'TODO.md').read_text())
        original = (self.root/'DEFERRED.md').read_bytes()
        change_state(self.root, 'sync', include_optional=True)
        self.assertEqual(original, (self.root/'DEFERRED.md').read_bytes())
        change_state(self.root, 'undefer', ident='01.01')
        done_task(self.root, '90.01', message='Separately authorized', include_optional=True)
        self.assertNotIn('90.01 —', (self.root/'DEFERRED.md').read_text())
        self.assertIn('90.01 —', (self.root/'DONE.md').read_text())
        change_state(self.root, 'sync'); self.checked()

    def test_all_native_mutations_keep_views_current_without_adapter(self):
        self.views(); self.add(aliases=['first'])
        actions = [lambda: edit_task(self.root, 'first', changes={'description': 'Changed'}),
                   lambda: change_state(self.root, 'select', ident='first'),
                   lambda: note_task(self.root, 'first', message='Progress'),
                   lambda: change_state(self.root, 'select', clear=True),
                   lambda: change_state(self.root, 'defer', ident='first', reason='Wait'),
                   lambda: change_state(self.root, 'undefer', ident='first'),
                   lambda: done_task(self.root, 'first', message='Passed'),
                   lambda: reopen_task(self.root, 'first', reason='Review'),
                   lambda: remove_tasks(self.root, ['first']),
                   lambda: restore_task(self.root, 'first'),
                   lambda: change_sequence(self.root, 'add', 'work', title='Work', items=['first']),
                   lambda: change_sequence(self.root, 'edit', 'work', description='Updated'),
                   lambda: change_sequence(self.root, 'remove', 'work')]
        for action in actions:
            action(); self.checked()
        self.assertFalse((self.root/'.queuetie/views.json').exists())

    def test_regeneration_missing_and_stale_views_is_idempotent_and_check_readonly(self):
        self.views(); self.add(); before = self.files()
        for name in ('TODO.md', 'DONE.md', 'DEFERRED.md', '.queuetie/QUEUE.md'):
            (self.root/name).unlink()
        missing = self.files(); self.cli('check', '--generated', code=2)
        self.assertEqual(missing, self.files())
        self.cli('sync'); self.checked()
        self.assertEqual({k: v[0] for k, v in before.items()}, {k: v[0] for k, v in self.files().items()})
        after = self.files(); self.cli('sync'); self.assertEqual(after, self.files())

    def test_unrelated_file_rejected_before_any_canonical_or_receipt_write(self):
        self.views(); self.add(); (self.root/'DONE.md').write_text('User-owned unrelated notes.\n')
        before = self.files()
        for operation in (lambda: done_task(self.root, '01.01', message='Evidence'),
                          lambda: edit_task(self.root, '01.01', changes={'title': 'Changed'}),
                          lambda: change_state(self.root, 'sync')):
            with self.assertRaisesRegex(TaskError, 'unrelated file'):
                operation()
            self.assertEqual(before, self.files())

    def test_output_and_intro_path_collisions_are_rejected(self):
        for value in ('TASKS.md', 'COMPLETIONS.md', '.task-state.lock', 'queuetie.toml',
                      '../escape.md', '/tmp/escape.md', '.git/config', 'TODO.md/child'):
            with self.subTest(value=value):
                text = 'schema=1\n[files]\ndone="COMPLETIONS.md"\ntodo="queue.md"\n[views]\npending="TODO.md"\ncompleted=' + json.dumps(value) + '\n'
                (self.root/'queuetie.toml').write_text(text)
                with self.assertRaises(TaskError):
                    Config.load(self.root)
        (self.root/'queuetie.toml').write_text('schema=1\n[files]\ntodo="queue.md"\n[views]\npending="TODO.md"\npending_intro_file="TASKS.md"\n')
        with self.assertRaises(TaskError):
            Config.load(self.root)

    def test_symlinks_hardlinks_directories_and_fifo_outputs_are_refused(self):
        self.views(); self.add(); path = self.root/'DONE.md'
        path.unlink(); path.symlink_to(self.root/'COMPLETIONS.md')
        self.cli('sync', code=2); path.unlink()
        os.link(self.root/'COMPLETIONS.md', path)
        self.cli('sync', code=2); path.unlink()
        path.mkdir(); self.cli('sync', code=2); path.rmdir()
        os.mkfifo(path); self.cli('sync', code=2); path.unlink()
        self.cli('sync'); self.checked()

    def test_missing_or_invalid_intro_fails_before_a_mutation(self):
        (self.root/'POLICY.md').write_text('Policy')
        self.views('pending_intro_file="POLICY.md"\n'); self.add()
        for data in (None, b'\xff', b'Bad\0intro'):
            path = self.root/'POLICY.md'
            if data is None: path.unlink()
            else: path.write_bytes(data)
            before = self.files()
            self.cli('done', '01.01', '-m', 'Evidence', code=2)
            self.assertEqual(before, self.files())

    def test_freshness_compares_input_content_without_manifest(self):
        (self.root/'POLICY.md').write_text('Policy')
        self.views('pending_intro_file="POLICY.md"\n'); self.add()
        (self.root/'POLICY.md').write_text('Changed policy')
        self.cli('check', '--generated', code=2)
        self.cli('sync'); self.checked()
        self.assertIn('Changed policy', (self.root/'TODO.md').read_text())

    def test_partial_view_publication_does_not_duplicate_completion_on_retry(self):
        self.views(); self.add()
        def fail(path, text):
            if path.name == 'DONE.md': raise OSError('injected derived publication failure')
            atomic_write(path, text)
        with mock.patch('queuetie.operations.atomic_write', side_effect=fail), self.assertRaises(OSError):
            done_task(self.root, '01.01', message='Evidence')
        done_task(self.root, '01.01', message='Evidence')
        self.assertEqual(self.checked()['journal']['managed_records'], 1)
        before = self.files(); change_state(self.root, 'sync'); self.assertEqual(before, self.files())

    def test_reopen_does_not_recycle_old_acceptance_or_promote_notes(self):
        self.views(); self.add(); done_task(self.root, '01.01', message='Old pass')
        reopen_task(self.root, '01.01', reason='Regression')
        note_task(self.root, '01.01', message='Not passing')
        self.assertNotIn('01.01 —', (self.root/'DONE.md').read_text())
        done_task(self.root, '01.01', message='New pass')
        completed = (self.root/'DONE.md').read_text()
        self.assertIn('New pass', completed); self.assertNotIn('Old pass', completed)
        self.assertNotIn('Not passing', completed); self.checked()

    def test_nested_output_paths_have_relative_canonical_links(self):
        (self.root/'queuetie.toml').write_text('schema=1\n[files]\ntasks="planning/All [tasks].md"\ntodo="queue.md"\ndone="history/Accepted.md"\n[views]\npending="views/TODO.md"\ncompleted="views/DONE.md"\n')
        initialize(self.root); self.add(); done_task(self.root, '01.01', message='Accepted')
        text = (self.root/'views/DONE.md').read_text()
        self.assertIn('../planning/All%20%5Btasks%5D.md#todo-01-01', text)
        self.assertIn('../history/Accepted.md#todo-01-01', text)
        self.assertIn(r'[planning/All \[tasks\].md]', text)
        self.checked()

    def test_generated_views_are_part_of_dry_run_proposal(self):
        self.views(); before = self.files()
        report = self.cli('add', '--title', 'Candidate', '--dry-run')
        paths = {r['path'] for r in report['files']}
        self.assertTrue({'TODO.md', 'DONE.md', 'DEFERRED.md'} <= paths)
        self.assertEqual(before, self.files())

    def test_config_round_trip_and_unknown_view_fields(self):
        self.views('preamble="Context"\npending_title="Pending"\n')
        config = Config.load(self.root)
        (self.root/'queuetie.toml').write_text(config.text())
        self.assertEqual(Config.load(self.root).views, config.views)
        for extra in ('unknown="x"', 'pending_title="bad\\ntitle"', 'pending_intro=1',
                      'pending_intro="text"\npending_intro_file="POLICY.md"'):
            text = 'schema=1\n[files]\ntodo="queue.md"\n[views]\npending="TODO.md"\n' + extra
            (self.root/'queuetie.toml').write_text(text)
            self.cli('sync', code=2)
