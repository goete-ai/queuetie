"""Epochs retain one gate identity and the existing completion/recovery semantics."""
import json
import os
import shlex
import sys
import tempfile
from pathlib import Path
from unittest import mock
from queuetie.authoring import prepare_editor
from queuetie.errors import TaskError
from queuetie.operations import initialize, add_task, done_task, change_state
from queuetie.sequence_ops import change_sequence
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker
from test_product import ProductCase


class EpochClosureTests(ProductCase):
    def setup_epoch(self, root=None, group='01', finish=True):
        root = root or self.root
        initialize(root, optional_groups=['90'])
        task, gate = group + '.01', 'G' + group + '.1'
        add_task(root, task, title='Implementation')
        add_task(root, gate, title='Integration gate', description='Exact acceptance contract.')
        change_sequence(root, 'add', 'delivery', title='Delivery', items=[task, gate],
                        description='Epoch description.\n\n| Rule | Value |\n| --- | --- |\n| Scope | Exact |')
        if finish:
            done_task(root, task, message='Implementation evidence.', include_optional=group=='90')
        return task, gate

    def test_descriptions_aliases_and_explicit_gate_closure(self):
        self.setup_epoch()
        before = Tracker(self.root).sequences['delivery'].description
        for flag in ('--sequence', '--series', '--epoch'):
            row = json.loads(self.cli('status', flag, 'delivery', '--json').stdout)['data']
            self.assertEqual(row['description'], before)
            self.assertTrue(row['closure']['ready'])
        result = json.loads(self.cli('done', '--epoch', 'delivery', '-m', 'Gate verified.\n\nSupporting commentary.', '--json').stdout)['data']
        self.assertEqual((result['task'], result['sequence'], result['closed']), ('G01.1', 'delivery', True))
        self.assertEqual(Tracker(self.root).sequences['delivery'].description, before)
        self.assertIn('Supporting commentary.', self.cli('status', 'G01.1', '--history').stdout)
        self.cli('check', '--strict-evidence', '--generated')

    def test_premature_closure_never_completes_members(self):
        self.setup_epoch(finish=False)
        before = self.files()
        result = self.cli('done', '--series', 'delivery', '-m', 'Too early', expected=2)
        self.assertIn('unmet prerequisites', result.stderr)
        self.assertEqual(before, self.files())

    def test_unknown_empty_and_ungated_sequences_refuse_without_writes(self):
        initialize(self.root)
        change_sequence(self.root, 'add', 'empty', title='Empty')
        add_task(self.root, '01.01', title='Step')
        change_sequence(self.root, 'add', 'ungated', title='Ungated', items=['01.01'])
        for name in ('missing', 'empty', 'ungated'):
            before = self.files()
            self.cli('done', '--epoch', name, '--no-message', expected=2)
            self.assertEqual(before, self.files())

    def test_preview_retry_and_different_message_preserve_single_cycle(self):
        self.setup_epoch()
        before = self.files()
        result = json.loads(self.cli('done', '--epoch', 'delivery', '-m', 'Accepted', '--dry-run', '--json').stdout)['data']
        self.assertEqual(result['tasks'], ['G01.1'])
        self.assertEqual(before, self.files())
        self.cli('done', '--sequence', 'delivery', '-m', 'Accepted')
        before = self.files()
        self.cli('done', '--series', 'delivery', '-m', 'Accepted')
        self.assertEqual(before, self.files())
        self.cli('done', '--epoch', 'delivery', '-m', 'Changed', expected=2)
        self.assertEqual(before, self.files())
        self.assertEqual(len(Tracker(self.root).state['completions']['G01.1']), 1)

    def test_file_commentary_and_explicit_omission(self):
        self.setup_epoch()
        source = self.root / 'evidence.txt'
        source.write_text('Exact source-backed acceptance.\n')
        self.cli('done', '--epoch', 'delivery', '--message-file', str(source))
        self.assertIn('Exact source-backed acceptance.', self.cli('status', 'G01.1', '--history').stdout)
        self.cli('reopen', 'G01.1', '--reason', 'Recheck')
        self.cli('done', '--epoch', 'delivery', '--no-message')
        self.assertEqual(len(Tracker(self.root).state['completions']['G01.1']), 2)

    def test_optional_gate_requires_explicit_enablement(self):
        self.setup_epoch(group='90')
        before = self.files()
        self.cli('done', '--epoch', 'delivery', '-m', 'Optional', expected=2)
        self.assertEqual(before, self.files())
        self.cli('done', '--epoch', 'delivery', '-m', 'Optional', '--include-optional')
        self.assertTrue(Tracker(self.root).sequence_status('delivery')['closure']['closed'])

    def test_reopen_requires_gate_and_preserves_old_commentary(self):
        self.setup_epoch()
        self.cli('done', '--epoch', 'delivery', '-m', 'Original acceptance')
        self.cli('reopen', '01.01', '--reason', 'Correction', expected=2)
        self.cli('reopen', '01.01', '--also', 'G01.1', '--reason', 'Correction')
        self.assertFalse(Tracker(self.root).sequence_status('delivery')['closure']['closed'])
        self.cli('done', '--epoch', 'delivery', '-m', 'Still early', expected=2)
        self.cli('done', '01.01', '-m', 'Corrected')
        self.cli('done', '--epoch', 'delivery', '-m', 'New acceptance')
        history = self.cli('status', 'G01.1', '--history').stdout
        self.assertIn('Original acceptance', history)
        self.assertIn('New acceptance', history)
        self.cli('check', '--strict-evidence', '--generated')

    def test_recovery_at_all_publication_boundaries(self):
        for after in (False, True):
            for step in range(1, 6):
                with self.subTest(after=after, step=step), tempfile.TemporaryDirectory() as folder:
                    root = Path(folder)
                    self.setup_epoch(root=root)
                    count = 0
                    def writer(path, text):
                        nonlocal count
                        count += 1
                        if count == step and not after:
                            raise OSError('injected before publication')
                        atomic_write(path, text)
                        if count == step and after:
                            raise OSError('injected after publication')
                    with mock.patch('queuetie.operations.atomic_write', side_effect=writer):
                        with self.assertRaises(OSError):
                            done_task(root, 'delivery', sequence=True, message='Accepted')
                    done_task(root, 'delivery', sequence=True, message='Accepted')
                    tracker = Tracker(root)
                    self.assertTrue(tracker.sequence_status('delivery')['closure']['closed'])
                    self.assertEqual(len(tracker.state['completions']['G01.1']), 1)
                    self.assertEqual((root/'TODO.md').read_text(), tracker.markdown())

    def test_editor_commentary_and_sequence_conflict(self):
        self.setup_epoch()
        editor = self.root/'editor with spaces.py'
        editor.write_text('import pathlib,sys\npathlib.Path(sys.argv[1]).write_text("Editor gate evidence")\n')
        env = {'VISUAL': shlex.join([sys.executable, str(editor)])}
        with mock.patch.dict(os.environ, env):
            draft = prepare_editor(self.root, 'done', 'delivery', sequence=True)
        self.addCleanup(draft.discard)
        change_sequence(self.root, 'edit', 'delivery', description='Changed contract')
        before = self.files()
        with self.assertRaisesRegex(TaskError, 'changed during editor'):
            done_task(self.root, 'delivery', sequence=True, message=draft.text, expected_revision=draft.revision)
        self.assertEqual(before, self.files())
        with mock.patch.dict(os.environ, env):
            self.cli('done', '--epoch', 'delivery', '--editor')
        self.assertIn('Editor gate evidence', self.cli('status', 'G01.1', '--history').stdout)

    def test_gate_contract_edit_invalidates_editor_revision(self):
        self.setup_epoch()
        from queuetie.authoring import EditorRevision, _signature
        from queuetie.operations import edit_task
        tracker = Tracker(self.root)
        revision = EditorRevision(tracker.root, 'done', 'delivery', True, tracker.config.raw,
                                  tracker.policy_bytes, _signature(tracker, 'delivery', True))
        edit_task(self.root, 'G01.1', changes={'description':'Changed gate contract'})
        with self.assertRaisesRegex(TaskError, 'changed during editor'):
            done_task(self.root, 'delivery', sequence=True, message='Stale', expected_revision=revision)

    def test_shell_completion_offers_only_selectable_final_gates_and_optional_flag(self):
        from queuetie.shell_completion import suggest
        self.setup_epoch()
        words=['--root',str(self.root),'done','--epoch']
        self.assertEqual(suggest([*words,'']),['delivery'])
        self.assertIn('--include-optional',suggest([*words,'delivery','--']))
        done_task(self.root,'delivery',sequence=True,message='Accepted')
        self.assertEqual(suggest([*words,'']),[])

    def test_optional_epoch_completion_candidates_require_opt_in(self):
        from queuetie.shell_completion import suggest
        self.setup_epoch(group='90')
        words=['--root',str(self.root),'done','--series']
        self.assertEqual(suggest([*words,'']),[])
        self.assertEqual(suggest([*words,'--include-optional','']),['delivery'])
