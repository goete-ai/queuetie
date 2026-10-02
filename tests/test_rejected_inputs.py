"""27.01: bounded reasons, explicit private editors and fail-closed input binding."""
from contextlib import redirect_stderr, redirect_stdout
import io
import json
import os
from pathlib import Path
import shlex
import shutil
import stat
import subprocess
import sys
import time
from unittest import mock

from queuetie.cli import build_parser, COMMANDS
from queuetie.commitments import disposition_tasks
from queuetie.errors import TaskError
from queuetie.notes import note_task
from queuetie.operations import add_task, edit_task
from queuetie.shell_completion import suggest
from queuetie.text_input import CAPTURE_REASON_MAX_BYTES, CAPTURE_DESCRIPTION_MAX_BYTES
from queuetie.tracker import Tracker
from disposition_storage_support import managed, forbid_providers
from test_product import ROOT
from unplanned_commitment_support import CommitmentCase, invoke


class RejectedInputTests(CommitmentCase):
    def test_missing_blank_nul_and_surrogate_reasons_fail_for_creation_and_rejection(self):
        for reason in (None, '', ' \t\r\n\u2003\u00a0 ', 'No\0reason', '\ud800'):
            for creation in (False, True):
                with self.subTest(reason=repr(reason), creation=creation):
                    before = managed(self.root)
                    with forbid_providers(), self.assertRaises(TaskError):
                        if creation:
                            add_task(self.root, title='Rejected idea', disposition='rejected', reason=reason)
                        else:
                            disposition_tasks(self.root, ['idea'], 'rejected', reason=reason)
                    self.assertEqual(managed(self.root), before)
        for args in (['disposition', 'idea', '--to', 'rejected'],
                     ['add', '--title', 'Missing reason', '--disposition', 'rejected']):
            self.call(*args, expected=2)
        self.assertEqual(Tracker(self.root).tasks['01.01'].disposition, 'planned')

    def test_utf8_reason_limit_for_both_commands_inline_file_and_stdin_is_before_trim(self):
        exact = '雪' * (CAPTURE_REASON_MAX_BYTES // 3) + 'x' * (CAPTURE_REASON_MAX_BYTES % 3)
        file = self.root / 'reason with spaces.md'
        for prefix in (['disposition', 'idea', '--to', 'rejected'],
                       ['add', '--title', 'Rejected capture', '--disposition', 'rejected']):
            for text in (exact, exact + ' ', '\n' + exact):
                file.write_bytes(text.encode())
                for flags, stream in ((['--reason', text], None), (['--reason-file', str(file)], None),
                                      (['--reason-file', '-'], io.BytesIO(text.encode()))):
                    with self.subTest(command=prefix[0], source=flags[0], size=len(text.encode())):
                        before = managed(self.root)
                        result = self.call(*prefix, *flags, '--dry-run', stdin=stream,
                                           expected=0 if text == exact else 2)
                        if text == exact:
                            actual = result['planning']['reason'] if prefix[0] == 'add' else result['reason']
                            self.assertEqual(actual, exact)
                        else:
                            self.assertIn(str(CAPTURE_REASON_MAX_BYTES), result['message'])
                        self.assertEqual(managed(self.root), before)

    def test_unicode_crlf_file_and_short_read_stdin_are_captured_once_without_provider(self):
        class ShortReads(io.BytesIO):
            def __init__(self, data): super().__init__(data); self.sizes = []
            def read(self, size=-1): self.sizes.append(size); return super().read(min(size, 2))
        raw = '  Décision 雪\r\nSecond line\rThird\n  '.encode()
        stream = ShortReads(raw)
        with forbid_providers():
            result = self.change('idea', '--to', 'rejected', '--reason-file', '-', stdin=stream)
        self.assertEqual(result['reason'], raw.decode().strip())
        self.assertEqual(stream.tell(), len(raw)); self.assertFalse(stream.closed)
        self.assertTrue(all(0 < n <= CAPTURE_REASON_MAX_BYTES + 1 for n in stream.sizes))
        file = self.root / 'reason'; file.write_bytes(raw)
        capture = self.call('add', '--title', 'Retain decision', '--disposition', 'rejected', '--reason-file', str(file))
        self.assertEqual(capture['planning_decision']['reason'], raw.decode().strip())
        self.strict()

    def test_reason_files_reject_managed_aliases_special_files_and_invalid_utf8_without_writes(self):
        tracker = Tracker(self.root)
        symlink, hardlink = self.root / 'managed symlink', self.root / 'managed hardlink'
        symlink.symlink_to(tracker.config.tasks); os.link(tracker.config.tasks, hardlink)
        invalid = self.root / 'invalid'; invalid.write_bytes(b'\xff')
        nul = self.root / 'nul'; nul.write_bytes(b'Bad\0text')
        blank = self.root / 'blank'; blank.write_bytes(b' \n')
        fifo = self.root / 'fifo'; os.mkfifo(fifo)
        paths = [*tracker.config.managed_paths(), symlink, hardlink, invalid, nul, blank,
                 fifo, self.root, self.root / 'missing', Path('/dev/null')]
        for prefix in (['disposition', 'idea', '--to', 'rejected'],
                       ['add', '--title', 'Rejected capture', '--disposition', 'rejected']):
            for path in paths:
                with self.subTest(command=prefix[0], path=path):
                    before = managed(self.root)
                    self.call(*prefix, '--reason-file', str(path), expected=2)
                    self.assertEqual(managed(self.root), before)

    def test_contradictions_fail_before_file_editor_model_or_writer_activity(self):
        cases = [
            ['disposition', 'idea', '--to', 'rejected', '--group-only', '--reason-file', '-'],
            ['disposition', 'idea', '--to', 'rejected', '--in-sequence', 'x', '--at-start', '--reason-file', '-'],
            ['disposition', 'idea', '--to', 'rejected', '--reason-editor', '--dry-run'],
            ['disposition', 'idea', '--to', 'unplanned', '--reason-editor'],
            ['disposition', 'idea', '--to', 'rejected', '--reason', 'x', '--reason-editor'],
            ['disposition', 'idea', '--to', 'rejected', '--reason-editor', '--reason-editor'],
            ['add', '--title', 'No editor', '--disposition', 'rejected', '--reason-editor', '--dry-run'],
            ['add', '--title', 'One editor only', '--disposition', 'rejected', '--reason-editor', '--editor'],
            ['add', '--title', 'Missing reason', '--disposition', 'rejected', '--editor'],
            ['add', '--title', 'Wrong disposition', '--disposition', 'unplanned', '--reason-editor'],
            ['add', 'G01.1', '--title', 'Gate', '--disposition', 'rejected', '--reason-editor'],
            ['add', '--sequence', 'x', '--title', 'Sequence', '--reason-editor'],
            ['add', '--title', 'Two stdin readers', '--disposition', 'rejected', '--reason-file', '-', '--description-file', '-'],
        ]
        for words in cases:
            with self.subTest(words=words), forbid_providers(), \
                 mock.patch('queuetie.commitments.acquire_text', side_effect=AssertionError('reason read')), \
                 mock.patch('queuetie.text_input.acquire_text', side_effect=AssertionError('input read')), \
                 mock.patch('queuetie.authoring.prepare_editor', side_effect=AssertionError('description editor')), \
                 mock.patch('queuetie.planning_reason.prepare_reason_editor', side_effect=AssertionError('reason editor')):
                before = managed(self.root)
                error = self.call(*words, expected=2)
                self.assertEqual(error['code'], 'invalid_arguments')
                self.assertEqual(managed(self.root), before)

    def test_human_output_escapes_terminal_controls_while_json_retains_exact_reason(self):
        reason = 'Not needed café\nsecond\x1b[31m\u202e\x85'
        for words in (['disposition', 'idea', '--to', 'rejected'],
                      ['add', '--title', 'Rejected feature', '--disposition', 'rejected']):
            code, out, err = invoke(self.root, *words, '--reason', reason, '--dry-run', human=True)
            self.assertEqual((code, err), (0, ''))
            self.assertNotIn('\x1b', out); self.assertNotIn('\u202e', out); self.assertNotIn('\x85', out)
            self.assertIn('rejected', out)
        result = self.change('idea', '--to', 'rejected', '--reason', reason)
        self.assertEqual(result['reason'], reason.strip())
        self.assertFalse(result['completion_evidence'])
        self.assertEqual(self.call('status', 'idea')['planning_decision']['reason'], reason.strip())

    def test_completion_exposes_rejection_and_reason_editors_without_provider_or_implicit_placement(self):
        with forbid_providers(), mock.patch('queuetie.shell_completion.Tracker', side_effect=AssertionError('read project')):
            self.assertEqual(suggest(['disposition', 'idea', '--to', 'r']), ['rejected'])
            self.assertEqual(suggest(['add', '--disposition=r']), ['--disposition=rejected'])
            self.assertEqual(suggest(['add', '--reason-editor', '--disposition', '']), ['rejected'])
            self.assertEqual(suggest(['add', '--disposition', 'rejected', '--in-s']), [])
            self.assertEqual(suggest(['disposition', 'idea', '--to', 'rejected', '--in-s']), [])
            self.assertIn('--reason-editor', suggest(['disposition', 'idea', '--to', 'rejected', '--reason']))
            self.assertEqual(suggest(['add', '--disposition', 'planned', '--reason']), [])
            self.assertEqual(suggest(['add', '--sequence', 'x', '--rea']), [])
            self.assertNotIn('--reason-editor', suggest(['disposition', 'idea', '--reason-file', 'r', '--rea']))
            self.assertNotIn('--reason-editor', suggest(['disposition', 'idea', '--to', 'rejected', '--dry-run', '--rea']))
            self.assertNotIn('reject', COMMANDS)
            build_parser()
        self.change('idea', '--to', 'rejected', '--reason', 'No need')
        prefix = ['--root', str(self.root), 'disposition']
        before = managed(self.root)
        with forbid_providers():
            self.assertIn('01.01', suggest(prefix + ['--to', 'rejected', '']))
            self.assertNotIn('01.01', suggest(prefix + ['--to', 'planned', '']))
            self.assertNotIn('01.01', suggest(prefix + ['--to', 'unplanned', '']))
        self.assertEqual(managed(self.root), before)


class RejectedReasonEditorTests(CommitmentCase):
    def setUp(self):
        super().setUp()
        self.case = self.root / 'reason editor case.json'
        self.editor = shlex.join([sys.executable, str(ROOT / 'tests/fake_editor.py'), str(self.case)])

    def execute_editor(self, words, case, *, expected=0, diagnostics=''):
        self.case.write_text(json.dumps(case), encoding='utf-8')
        with mock.patch.dict(os.environ, {'VISUAL': '', 'EDITOR': self.editor, 'PYTHONPATH': str(ROOT / 'src')}):
            code, out, err = invoke(self.root, *words)
        self.assertEqual(code, expected, out + err)
        self.assertNotIn('Traceback', err)
        if code:
            self.assertEqual(out, '')
            error = json.loads(err)['error']
            if 'draft_path' in error['details']:
                self.addCleanup(shutil.rmtree, Path(error['details']['draft_path']).parent, True)
            return error
        self.assertEqual(err, diagnostics)
        return json.loads(out)['data']

    def test_explicit_reason_editor_uses_private_empty_draft_and_publishes_only_rejection(self):
        capture = self.root / 'editor capture.json'
        before = Tracker(self.root)
        with forbid_providers():
            result = self.execute_editor(['disposition', 'idea', '--to', 'rejected', '--reason-editor'],
                {'text': '  Décision\r\nNot implementing.  ', 'capture': str(capture), 'atomic': True,
                 'stdout': 'editor diagnostics'}, diagnostics='editor diagnostics\n')
        info = json.loads(capture.read_text())
        self.assertEqual((info['seed'], info['mode'], info['directory_mode']), ('', 0o600, 0o700))
        self.assertFalse(Path(info['argv'][-1]).parent.exists())
        self.assertEqual(result['reason'], 'Décision\r\nNot implementing.')
        self.assertFalse(result['completion_evidence'])
        self.assertEqual(Tracker(self.root).file_bytes('done'), before.file_bytes('done'))
        self.strict()

    def test_rejected_creation_reason_editor_and_description_editor_are_distinct_explicit_inputs(self):
        created = self.execute_editor(['add', '--title', 'Rejected from capture', '--disposition', 'rejected',
            '--reason-editor', '--description', 'Feature remains identifiable.'], {'text': 'No implementation'})
        self.assertEqual(created['disposition'], 'rejected')
        self.assertEqual(created['description'], 'Feature remains identifiable.')
        self.assertEqual(created['planning_decision']['reason'], 'No implementation')
        second = self.execute_editor(['add', '--title', 'Describe rejected feature', '--disposition', 'rejected',
            '--reason', 'Explicit independent reason', '--editor'], {'text': 'Description, not the reason.'})
        self.assertEqual(second['description'], 'Description, not the reason.')
        self.assertEqual(second['planning_decision']['reason'], 'Explicit independent reason')
        self.strict()

    def test_reason_editor_size_is_exact_utf8_bytes_and_oversize_retains_unpublished_draft(self):
        exact = 'é' * (CAPTURE_REASON_MAX_BYTES // 2)
        self.execute_editor(['disposition', 'idea', '--to', 'rejected', '--reason-editor'], {'text': exact})
        before = managed(self.root)
        for words in (['disposition', 'idea', '--to', 'rejected', '--amend-reason', '--reason-editor'],
                      ['add', '--title', 'Too large', '--disposition', 'rejected', '--reason-editor']):
            error = self.execute_editor(words, {'text': exact + 'x', 'stdout': 'retained diagnostics'}, expected=2)
            draft = Path(error['details']['draft_path'])
            self.assertEqual(draft.read_bytes(), (exact + 'x').encode())
            self.assertEqual(stat.S_IMODE(draft.parent.stat().st_mode), 0o700)
            self.assertEqual(Path(error['details']['editor_output_path']).read_text(), 'retained diagnostics\n')
            self.assertEqual(managed(self.root), before)

    def test_failed_blank_invalid_deleted_symlink_or_fifo_reason_drafts_never_publish(self):
        target = Tracker(self.root).config.tasks
        cases = [{'text': ''}, {'text': ' \u2003\n'}, {'text': 'Invalid\0reason'}, {'hex': 'ff'},
                 {'symlink': str(target)}, {'fifo': True}, {'delete': True},
                 {'text': 'Good but editor failed', 'exit': 7, 'stdout': 'retain output'}]
        for case in cases:
            with self.subTest(case=case):
                before = managed(self.root)
                error = self.execute_editor(['disposition', 'idea', '--to', 'rejected', '--reason-editor'], case, expected=2)
                self.assertIn('draft_path', error['details'])
                self.assertTrue(Path(error['details']['draft_path']).parent.is_dir())
                self.assertEqual(managed(self.root), before)

    def test_reason_amendment_editor_retains_the_prior_rejection_and_never_recycles_evidence(self):
        self.change('idea', '--to', 'rejected', '--reason', 'Old rationale')
        capture = self.root / 'capture.json'
        before = managed(self.root)
        error = self.execute_editor(['disposition', 'idea', '--to', 'rejected', '--reason-editor'],
                                    {'text': 'Changed rationale'}, expected=2)
        self.assertEqual(error['code'], 'conflict'); self.assertEqual(managed(self.root), before)
        self.execute_editor(['disposition', 'idea', '--to', 'rejected', '--amend-reason', '--reason-editor'],
                            {'text': 'Changed rationale', 'capture': str(capture)})
        history = self.call('status', 'idea', '--history')['planning_history']
        self.assertEqual([e['reason'] for e in history], ['Old rationale', 'Changed rationale'])
        self.assertEqual(json.loads(capture.read_text())['seed'], '')
        self.assertFalse(any(e['completion_evidence'] for e in history))
        self.strict()

    def test_real_editor_does_not_hold_writer_lock_and_concurrent_notes_are_preserved_on_refusal(self):
        ready, release = self.root / 'ready', self.root / 'release'
        self.case.write_text(json.dumps({'text': 'Draft rejection', 'ready': str(ready), 'release': str(release)}))
        env = dict(os.environ, VISUAL='', EDITOR=self.editor, PYTHONPATH=str(ROOT / 'src'))
        argv = [sys.executable, '-B', '-m', 'queuetie', '--root', str(self.root), 'disposition',
                'idea', '--to', 'rejected', '--reason-editor', '--json']
        process = subprocess.Popen(argv, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        try:
            deadline = time.monotonic() + 20
            while not ready.exists() and process.poll() is None and time.monotonic() < deadline:
                time.sleep(.01)
            self.assertTrue(ready.exists(), 'editor did not reach barrier')
            # A real second writer must succeed while the first process edits.
            other = subprocess.run([sys.executable, '-B', '-m', 'queuetie', '--root', str(self.root),
                'note', 'idea', '-m', 'Concurrent observation', '--json'], env=env, capture_output=True,
                text=True, timeout=10)
            self.assertEqual(other.returncode, 0, other.stderr)
            accepted = managed(self.root)
            release.write_text('release')
            out, err = process.communicate(timeout=20)
            self.assertEqual((process.returncode, out), (2, ''), err)
            error = json.loads(err)['error']
            self.assertEqual(error['details']['reason'], 'stale_reason_draft')
            draft = Path(error['details']['draft_path'])
            self.addCleanup(shutil.rmtree, draft.parent, True)
            self.assertEqual(draft.read_text(), 'Draft rejection')
            self.assertEqual(managed(self.root), accepted)
            self.assertEqual(Tracker(self.root).tasks['01.01'].disposition, 'planned')
        finally:
            release.write_text('release')
            if process.poll() is None: process.kill()
            process.communicate(timeout=10)

    def test_reason_creation_editor_refuses_changed_configuration_or_catalogue_and_retains_draft(self):
        for operation in ('note', 'edit'):
            with self.subTest(operation=operation):
                if operation == 'note': words = ['note', 'idea', '-m', 'Concurrent note']
                else: words = ['edit', 'idea', '--description', 'Changed during draft']
                command = [sys.executable, '-B', '-m', 'queuetie', '--root', str(self.root), *words]
                error = self.execute_editor(['add', '--title', 'Not published', '--disposition', 'rejected', '--reason-editor'],
                    {'text': 'No implementation', 'commands': [command]}, expected=2)
                self.assertEqual(error['details']['reason'], 'stale_reason_draft')
                self.assertEqual(set(Tracker(self.root).tasks), {'01.01'})
                self.assertEqual(Tracker(self.root).state.get('planning_events', []), [])
        self.strict()

    def test_cancelled_reason_editor_retains_private_draft_with_interrupted_envelope(self):
        real_run = subprocess.run
        def interrupt_editor(argv, *args, **kwargs):
            if str(ROOT / 'tests' / 'fake_editor.py') in [str(arg) for arg in argv]:
                raise KeyboardInterrupt
            return real_run(argv, *args, **kwargs)
        with mock.patch.dict(os.environ, {'VISUAL': '', 'EDITOR': self.editor}), \
             mock.patch('queuetie.authoring.subprocess.run', side_effect=interrupt_editor):
            code, out, err = invoke(self.root, 'disposition', 'idea', '--to', 'rejected', '--reason-editor')
        self.assertEqual((code, out), (130, ''), err)
        error = json.loads(err)['error']
        self.assertEqual(error['code'], 'interrupted')
        draft = Path(error['details']['draft_path'])
        self.addCleanup(shutil.rmtree, draft.parent, True)
        self.assertTrue(draft.is_file())
        self.assertEqual(Tracker(self.root).tasks['01.01'].disposition, 'planned')

    def test_rejected_description_editor_remains_bounded_independently_of_reason(self):
        before = managed(self.root)
        error = self.execute_editor(['add', '--title', 'Not published', '--disposition', 'rejected',
            '--reason', 'Small valid reason', '--editor'], {'text': 'x' * (CAPTURE_DESCRIPTION_MAX_BYTES + 1)}, expected=2)
        self.assertIn(str(CAPTURE_DESCRIPTION_MAX_BYTES), error['message'])
        self.assertEqual(managed(self.root), before)
