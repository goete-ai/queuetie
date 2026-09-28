"""Real editor subprocesses cannot publish drafts across managed move generations."""
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys

from queuetie import move_tasks
from queuetie.operations import edit_task
from queuetie.tracker import Tracker
from sequence_move_support import MoveCase, inline
from sequence_transfer_support import managed, move, fresh

ROOT = Path(__file__).resolve().parents[1]


class MoveEditorTests(MoveCase):
    def editor(self, operation, ident, commands, *, sequence=False, expected=2):
        case = self.root/'editor case.json'
        case.write_text(json.dumps(dict(text='Explicit new editor text.\n', commands=commands,
                                       stdout='Editor diagnostics must not corrupt JSON.')))
        env = dict(os.environ, PYTHONPATH=str(ROOT/'src'),
                   EDITOR=shlex.join([sys.executable, str(ROOT/'tests/fake_editor.py'), str(case)]))
        env.pop('VISUAL', None)
        args = [sys.executable, '-m', 'queuetie', '--root', str(self.root), operation, ident,
                '--editor', '--json']
        if sequence:
            args.append('--sequence')
        result = subprocess.run(args, cwd=self.root, env=env, text=True, capture_output=True, timeout=60)
        self.assertEqual(result.returncode, expected, result.stdout+result.stderr)
        self.assertNotIn('Traceback', result.stderr)
        if expected:
            self.assertEqual(result.stdout, '')
            error = json.loads(result.stderr)['error']
            self.assertEqual(error['code'], 'conflict')
            draft = Path(error['details']['draft_path'])
            self.addCleanup(shutil.rmtree, draft.parent, True)
            self.assertEqual(draft.read_text(), 'Explicit new editor text.\n')
            self.assertEqual(draft.stat().st_mode & 0o777, 0o600)
            self.assertIn('Editor diagnostics', Path(error['details']['editor_output_path']).read_text())
        else:
            self.assertEqual(json.loads(result.stdout)['command'], operation)
        return result

    def command(self, request):
        return [sys.executable, '-m', 'queuetie', '--root', str(self.root), 'move', *inline(request), '--json']

    def roundtrip(self, target='01.02'):
        position = self.before.sequences['alpha'].items.index(target)
        outward = dict(targets=[target], source={target: dict(sequence='alpha', position=position)},
                       destination='beta', position=0, request_id='editor-out')
        inward = dict(targets=[target], source={target: dict(sequence='beta', position=0)},
                      destination='alpha', position=position, request_id='editor-back')
        return [self.command(outward), self.command(inward)]

    def test_task_description_draft_rejects_a_move_away_and_back(self):
        original = self.before.catalogue_text
        journal = self.before.config.done.read_bytes()
        self.editor('edit', 'alias-01.02', self.roundtrip())
        tracker = Tracker(self.root)
        self.assertEqual(tracker.catalogue_text, original)
        self.assertEqual(len(tracker.state['sequence_transfers']), 2)
        self.assertEqual(tracker.config.done.read_bytes(), journal)

    def test_completion_draft_rejects_a_move_away_and_back_without_false_done(self):
        journal = self.before.config.done.read_bytes()
        self.editor('done', '01.01', self.roundtrip('01.01'))
        tracker = Tracker(self.root)
        self.assertFalse(tracker.tasks['01.01'].done)
        self.assertEqual(tracker.config.done.read_bytes(), journal)
        self.assertEqual(len(tracker.state['sequence_transfers']), 2)

    def test_sequence_description_draft_rejects_roundtrip_membership(self):
        original = self.before.sequences['alpha'].description
        self.editor('edit', 'alpha', self.roundtrip(), sequence=True)
        self.assertEqual(Tracker(self.root).sequences['alpha'].description, original)

    def test_independent_editor_is_not_invalidated_by_an_unrelated_transfer(self):
        self.editor('edit', '09.02', [self.command(move())], expected=0)
        tracker = Tracker(self.root)
        self.assertEqual(tracker.tasks['09.02'].description, 'Explicit new editor text.')
        self.assertEqual(tracker.sequences['beta'].items, ('01.02', '02.01'))

    def test_completed_editor_edit_invalidates_a_transfer_review(self):
        _, preview = move_tasks(self.root, move(), dry_run=True)
        self.editor('edit', '01.02', [], expected=0)
        saved = managed(self.root)
        error = self.call(*inline(move()), '--expected-revision', preview['revision'], code=2)
        self.assertEqual(error['details']['reason'], 'stale_revision')
        self.assertEqual(managed(self.root), saved)

    def test_move_does_not_invoke_ambient_editor_in_preview_or_application(self):
        from unittest import mock
        sentinel = self.root/'editor-ran'
        with mock.patch.dict(os.environ, {'VISUAL': 'touch '+str(sentinel), 'EDITOR': 'touch '+str(sentinel)}):
            self.call(*inline(move()), '--dry-run')
            self.call(*inline(move()))
        self.assertFalse(sentinel.exists())
