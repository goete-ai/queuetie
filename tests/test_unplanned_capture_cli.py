"""26.01: explicit CLI capture, bounded editor text, and nonexecuting completion."""
from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
import io
import json
import os
from pathlib import Path
import shlex
import shutil
import stat
import subprocess
import sys
from unittest import mock

from queuetie.cli import COMMANDS, build_parser, main
from queuetie.config import Config
from queuetie.operations import add_task, initialize
from queuetie.shell_completion import suggest
from queuetie.text_input import CAPTURE_DESCRIPTION_MAX_BYTES, CAPTURE_REASON_MAX_BYTES
from queuetie.tracker import Tracker
from disposition_storage_support import forbid_providers
from test_product import ProductCase, ROOT


class CaptureCase(ProductCase):
    def setUp(self):
        super().setUp()
        initialize(self.root)

    def invoke(self, *args, expected=0, stdin=None, stderr=''):
        with redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err:
            with mock.patch('sys.stdin', stdin if stdin is not None else io.StringIO('')):
                try:
                    code = main(['--root', str(self.root), *args, '--json'])
                except SystemExit as error:
                    code = error.code
        self.assertEqual(code, expected, out.getvalue() + err.getvalue())
        self.assertNotIn('Traceback', err.getvalue())
        if code:
            self.assertEqual(out.getvalue(), '')
            value = json.loads(err.getvalue())['error']
            path = value.get('details', {}).get('draft_path')
            if path:
                self.addCleanup(shutil.rmtree, Path(path).parent, True)
            return value
        self.assertEqual(err.getvalue(), stderr)
        return json.loads(out.getvalue())['data']

    def managed(self):
        config = Config.load(self.root)
        return {str(p.relative_to(config.root)): (p.read_bytes(), p.stat().st_mtime_ns,
                                                 stat.S_IMODE(p.stat().st_mode))
                for p in config.managed_paths() if p.exists()}

    def capture(self, *args, **kwargs):
        return self.invoke('add', '--title', 'Review café 雪', '--disposition', 'unplanned',
                           *args, **kwargs)


class UnplannedCaptureCliTests(CaptureCase):
    def test_planned_defaults_and_explicit_unplanned_keep_distinct_commitments(self):
        with forbid_providers():
            first = self.invoke('add', '--title', 'Default obligation')
            second = self.invoke('add', '--title', 'Explicit obligation', '--disposition', 'planned')
            idea = self.capture('--description', 'Review before committing.', '--aliases', 'idea',
                                '--labels', 'proposal', '--reason', 'No delivery decision yet.')
        self.assertEqual((first['disposition'], second['disposition'], idea['disposition']),
                         ('planned', 'planned', 'unplanned'))
        self.assertEqual(idea['task'], '01.03')
        self.assertFalse(idea['complete'])
        self.assertFalse(idea['selectable'])
        self.assertEqual(idea['planning_decision']['reason'], 'No delivery decision yet.')
        self.assertFalse(idea['planning_decision']['completion_evidence'])
        tracker = Tracker(self.root)
        self.assertEqual(tracker.resolve_id('idea'), '01.03')
        self.assertEqual(tracker.tasks['01.03'].labels, ['proposal'])
        self.assertNotIn('disposition', tracker.tasks['01.01'].metadata)
        self.assertNotIn('disposition', tracker.tasks['01.02'].metadata)
        self.assertEqual(self.invoke('next')['task'], '01.01')

    def test_optional_rationale_and_single_stdin_sources_preserve_authored_text(self):
        model = self.root / 'raw model.txt'
        model.write_bytes('\ufeff café\r\nline\rstill raw\n '.encode())
        description = self.root / 'description.md'
        description.write_text('Review only.\n', encoding='utf-8')
        with forbid_providers():
            absent = self.capture()
            reason = self.capture('--reason-file', '-', '--description-file', str(description),
                                  stdin=io.BytesIO('  Intake café\r\nSecond line.\n'.encode()))
            raw = self.capture('--reason', 'Retain exact request', '--description-file', '-',
                               '--model-provider', 'missing-provider', '--model-spec-file', str(model),
                               '--model-validation', 'skip', stdin=io.BytesIO(b'Body from stdin.\n'))
            spec = ' $(not-executed) \r\n\ufeffopaque\t '
            raw_stdin = self.capture('--reason-file', str(description), '--description', 'Explicit prose',
                                     '--model-provider', 'missing-provider', '--model-spec-file', '-',
                                     '--model-validation', 'skip', stdin=io.BytesIO(spec.encode()))
        self.assertIsNone(absent['planning_decision']['reason'])
        self.assertEqual(reason['planning_decision']['reason'], 'Intake café\r\nSecond line.')
        self.assertEqual(reason['description'], 'Review only.')
        self.assertEqual(raw['description'], 'Body from stdin.')
        self.assertEqual(raw['model_override'], {'provider': 'missing-provider',
                                                 'spec': model.read_bytes().decode()})
        self.assertEqual(raw_stdin['model_override']['spec'], spec)
        self.assertEqual(self.invoke('next')['task'], None)

    def test_argument_contradictions_refuse_before_input_editor_or_provider_work(self):
        cases = [
            ['add', '--title', 'Idea', '--disposition', 'unplanned', '--in-sequence', 'delivery'],
            ['add', 'G01.1', '--title', 'Gate', '--disposition', 'unplanned'],
            ['add', '--sequence', 'work', '--title', 'Container', '--disposition', 'planned'],
            ['add', '--sequence', 'work', '--title', 'Container', '--reason-file', '-'],
            ['add', '--title', 'Default', '--reason', 'Would otherwise be lost'],
            ['add', '--title', 'Planned', '--disposition', 'planned', '--reason-file', '-'],
            ['add', '--title', 'No rejected creation', '--disposition', 'rejected'],
            ['add', '--title', 'Repeated disposition', '--disposition', 'unplanned', '--disposition', 'planned'],
            ['add', '--title', 'Repeated reason', '--disposition', 'unplanned', '--reason', 'One', '--reason', 'Two'],
            ['add', '--title', 'Repeated file', '--disposition', 'unplanned', '--reason-file', '-', '--reason-file', '-'],
            ['add', '--title', 'Ambiguous reason', '--disposition', 'unplanned', '--reason', 'One', '--reason-file', '-'],
            ['edit', '01.01', '--disposition', 'unplanned'],
            ['edit', '01.01', '--reason', 'Not a planning transition'],
        ]
        before = self.managed()
        for words in cases:
            with self.subTest(words=words), forbid_providers(), \
                    mock.patch('queuetie.authoring.prepare_editor', side_effect=AssertionError('editor called')), \
                    mock.patch('queuetie.model_authoring.capture_model_input', side_effect=AssertionError('model input called')), \
                    mock.patch('queuetie.text_input.acquire_text', side_effect=AssertionError('input called')):
                error = self.invoke(*words, '--editor', expected=2)
                self.assertEqual(error['code'], 'invalid_arguments')
                self.assertEqual(before, self.managed())

    def test_every_pair_of_stdin_consumers_refuses_before_reading(self):
        fields = ('--description-file', '--reason-file', '--model-spec-file')
        before = self.managed()
        for first, second in ((0, 1), (0, 2), (1, 2)):
            args = [fields[first], '-', fields[second], '-']
            if 2 in (first, second):
                args += ['--model-provider', 'missing-provider', '--model-validation', 'skip']
            with self.subTest(fields=args), forbid_providers(), \
                    mock.patch('queuetie.model_authoring.capture_model_input', side_effect=AssertionError('model input called')):
                stream = io.BytesIO(b'must remain unread')
                error = self.capture(*args, stdin=stream, expected=2)
                self.assertEqual(error['code'], 'invalid_arguments')
                self.assertEqual(stream.tell(), 0)
                self.assertFalse(stream.closed)
                self.assertEqual(before, self.managed())

    def test_description_limit_is_in_utf8_bytes_for_inline_file_and_stdin(self):
        exact = '雪' * (CAPTURE_DESCRIPTION_MAX_BYTES // 3) + 'x' * (CAPTURE_DESCRIPTION_MAX_BYTES % 3)
        path = self.root / 'capture.md'
        for source in ('inline', 'file', 'stdin'):
            with self.subTest(source=source):
                path.write_bytes(exact.encode())
                args = ['--description', exact] if source == 'inline' else [
                    '--description-file', str(path) if source == 'file' else '-']
                row = self.capture(*args, stdin=io.BytesIO(exact.encode()))
                self.assertEqual(row['description'], exact)
                overflow = exact + 'x'
                path.write_bytes(overflow.encode())
                args = ['--description', overflow] if source == 'inline' else [
                    '--description-file', str(path) if source == 'file' else '-']
                before = self.managed()
                error = self.capture(*args, stdin=io.BytesIO(overflow.encode()), expected=2)
                self.assertIn(str(CAPTURE_DESCRIPTION_MAX_BYTES), error['message'])
                self.assertEqual(before, self.managed())

    def test_reason_limit_covers_unicode_inline_file_and_stdin_without_partial_capture(self):
        exact = '🧠' * (CAPTURE_REASON_MAX_BYTES // 4)
        path = self.root / 'reason.md'
        for source in ('inline', 'file', 'stdin'):
            with self.subTest(source=source):
                path.write_bytes(exact.encode())
                args = ['--reason', exact] if source == 'inline' else [
                    '--reason-file', str(path) if source == 'file' else '-']
                row = self.capture(*args, stdin=io.BytesIO(exact.encode()))
                self.assertEqual(row['planning_decision']['reason'], exact)
                path.write_bytes((exact + 'x').encode())
                args = ['--reason', exact + 'x'] if source == 'inline' else [
                    '--reason-file', str(path) if source == 'file' else '-']
                before = self.managed()
                error = self.capture(*args, stdin=io.BytesIO((exact + 'x').encode()), expected=2)
                self.assertIn(str(CAPTURE_REASON_MAX_BYTES), error['message'])
                self.assertEqual(before, self.managed())

    def test_explicit_model_policies_preserve_auto_required_and_skip(self):
        for policy in ('auto', 'required', 'skip'):
            with self.subTest(policy=policy):
                before = self.managed()
                row = self.capture('--model-provider', 'uninstalled-capture-provider', '--model-spec', 'opaque',
                                   '--model-validation', policy, expected=2 if policy == 'required' else 0)
                if policy == 'required':
                    self.assertEqual(row['code'], 'model_validation_failed')
                    self.assertEqual(row['details']['model_validation']['policy'], 'required')
                    self.assertEqual(before, self.managed())
                else:
                    self.assertEqual(row['model_validation']['policy'], policy)
                    resolution = row['model_validation']['results'][0]['model_resolution']
                    self.assertEqual(resolution['status'], 'unvalidated' if policy == 'auto' else 'unchecked')
                    self.assertEqual(row['disposition'], 'unplanned')

    def test_default_model_policy_remains_project_controlled(self):
        config = self.root / 'queuetie.toml'
        config.write_bytes(config.read_bytes() + b'\n[providers]\nauthoring_policy = "skip"\n')
        with forbid_providers():
            row = self.capture('--model-provider', 'uninstalled-capture-provider', '--model-spec', 'raw')
        self.assertEqual(row['model_validation']['policy'], 'skip')
        self.assertEqual(row['model_validation']['policy_source'], 'project')

    def test_preview_is_unplanned_without_reserving_an_id_or_creating_history(self):
        before = self.managed()
        row = self.capture('--reason', 'Review proposed capture', '--dry-run')
        self.assertTrue(row['dry_run'])
        self.assertEqual(row['fields']['01.01']['disposition'], {'before': None, 'after': 'unplanned'})
        self.assertFalse(row['event_identity_reserved'])
        self.assertEqual(before, self.managed())
        committed = self.capture('--reason', 'Publish the reviewed idea')
        self.assertEqual(committed['task'], '01.01')
        self.assertEqual(len(Tracker(self.root).state.get('completions', {})), 0)

    def test_human_preview_shows_rationale_without_terminal_controls_or_publication(self):
        reason = 'Retain café\nsecond line\x1b[31m\u202e'
        before = self.managed()
        with redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err:
            code = main(['--root', str(self.root), 'add', '--title', 'Review',
                         '--disposition', 'unplanned', '--reason', reason, '--dry-run'])
        self.assertEqual(code, 0)
        self.assertEqual(err.getvalue(), '')
        self.assertIn('Planning disposition: unplanned (new capture)', out.getvalue())
        self.assertIn('Capture rationale:', out.getvalue())
        self.assertIn('second line', out.getvalue())
        self.assertNotIn('\x1b', out.getvalue())
        self.assertNotIn('\u202e', out.getvalue())
        self.assertEqual(before, self.managed())

    def test_alias_edit_and_notes_retain_capture_provenance_and_raw_model(self):
        with forbid_providers():
            original = self.capture('--aliases', 'idea', '--labels', 'review', '--reason', 'Captured for review',
                                    '--model-provider', 'missing-provider', '--model-spec', ' exact\r\nraw ',
                                    '--model-validation', 'skip')
            decision = deepcopy(original['planning_decision'])
            edited = self.invoke('edit', 'idea', '--description', 'More detail', '--priority', '1',
                                 '--labels', 'expanded')
            self.invoke('note', 'idea', '-m', 'Interview results remain observations.')
            final = self.invoke('status', 'idea')
        self.assertEqual(edited['disposition'], 'unplanned')
        self.assertEqual(final['planning_decision'], decision)
        self.assertEqual(final['model_override'], original['model_override'])
        self.assertFalse(final['complete'])
        self.assertEqual(self.invoke('next')['task'], None)


class UnplannedCaptureEditorTests(CaptureCase):
    def setUp(self):
        super().setUp()
        self.case = self.root / 'editor case.json'
        self.editor = shlex.join([sys.executable, str(ROOT / 'tests/fake_editor.py'), str(self.case)])

    def edit(self, args, case, *, expected=0, stderr=''):
        self.case.write_text(json.dumps(case), encoding='utf-8')
        with mock.patch.dict(os.environ, {'VISUAL': '', 'EDITOR': self.editor}):
            return self.invoke(*args, '--editor', expected=expected, stderr=stderr)

    def test_unplanned_editor_accepts_exact_utf8_limit_and_keeps_private_oversize_draft(self):
        exact = 'é' * (CAPTURE_DESCRIPTION_MAX_BYTES // 2)
        capture = self.root / 'draft capture.json'
        row = self.edit(['add', '--title', 'Bounded idea', '--disposition', 'unplanned'],
                        {'text': exact, 'capture': str(capture)})
        self.assertEqual(row['description'], exact)
        info = json.loads(capture.read_text())
        self.assertEqual((info['mode'], info['directory_mode']), (0o600, 0o700))
        self.assertFalse(Path(info['argv'][-1]).parent.exists())
        before = self.managed()
        error = self.edit(['add', '--title', 'Oversize idea', '--disposition', 'unplanned'],
                          {'text': exact + 'x', 'stdout': 'editor diagnostic'}, expected=2)
        self.assertIn(str(CAPTURE_DESCRIPTION_MAX_BYTES), error['message'])
        draft = Path(error['details']['draft_path'])
        self.assertEqual(draft.read_bytes(), (exact + 'x').encode())
        self.assertEqual(stat.S_IMODE(draft.parent.stat().st_mode), 0o700)
        self.assertEqual(Path(error['details']['editor_output_path']).read_text(), 'editor diagnostic\n')
        self.assertEqual(before, self.managed())

    def test_edit_bound_is_derived_from_unplanned_alias_and_retains_decision(self):
        original = self.capture('--description', 'Initial review', '--aliases', 'idea', '--reason', 'Intake rationale')
        before = self.managed()
        error = self.edit(['edit', 'idea'], {'text': 'x' * (CAPTURE_DESCRIPTION_MAX_BYTES + 1)}, expected=2)
        self.assertIn(str(CAPTURE_DESCRIPTION_MAX_BYTES), error['message'])
        self.assertEqual(before, self.managed())
        row = self.edit(['edit', 'idea'], {'text': 'Revised review café.\n', 'atomic': True})
        self.assertEqual(row['description'], 'Revised review café.')
        self.assertEqual(row['disposition'], 'unplanned')
        self.assertEqual(row['planning_decision'], original['planning_decision'])

    def test_planned_description_and_unplanned_note_editors_keep_existing_size_scope(self):
        add_task(self.root, '01.01', title='Planned')
        idea = self.capture()
        large = 'x' * (CAPTURE_DESCRIPTION_MAX_BYTES + 1)
        row = self.edit(['edit', '01.01'], {'text': large})
        self.assertEqual(row['description'], large)
        before = Tracker(self.root).tasks[idea['task']].body
        self.edit(['note', idea['task']], {'text': large})
        tracker = Tracker(self.root)
        self.assertEqual(tracker.tasks[idea['task']].body, before)
        self.assertEqual(tracker.tasks[idea['task']].disposition, 'unplanned')

    def test_unplanned_editor_rejects_nonregular_and_invalid_utf8_without_publication(self):
        target = self.root / 'external text.md'
        target.write_text('Must not be imported through a draft symlink.')
        before = self.managed()
        for case in ({'symlink': str(target)}, {'fifo': True}, {'hex': 'ff'}):
            with self.subTest(case=case):
                error = self.edit(['add', '--title', 'Invalid draft', '--disposition', 'unplanned'],
                                  case, expected=2)
                self.assertIn('draft_path', error['details'])
                self.assertEqual(before, self.managed())


class UnplannedCaptureCompletionTests(CaptureCase):
    def test_task_capture_help_and_static_completion_do_not_load_a_project_or_provider(self):
        with forbid_providers(), mock.patch('queuetie.shell_completion.Tracker', side_effect=AssertionError('project read')):
            self.assertEqual(suggest(['add', '--disposition', '']), ['planned', 'unplanned', 'rejected'])
            self.assertEqual(suggest(['add', '--disposition=u']), ['--disposition=unplanned'])
            self.assertEqual(suggest(['status', '--disposition', 'r']), ['rejected'])
            self.assertEqual(suggest(['edit', '--dispo']), [])
            self.assertEqual(suggest(['add', '--sequence', 'work', '--dispo']), [])
            self.assertEqual(suggest(['add', '--sequence', 'work', '--rea']), [])
            self.assertEqual(suggest(['add', '--sequence', 'work', '--disposition', '']), [])
            self.assertEqual(suggest(['add', '--disposition', 'unplanned', '--in-s']), [])
            self.assertEqual(suggest(['add', '--disposition', 'unplanned', '--in-sequence', '']), [])
            self.assertEqual(suggest(['add', '--in-sequence', 'delivery', '--disposition', '']), ['planned'])
            self.assertEqual(suggest(['add', 'G01.1', '--disposition', '']), ['planned'])
            self.assertEqual(suggest(['add', '--reason', 'Review', '--disposition', '']), ['unplanned', 'rejected'])
            self.assertEqual(suggest(['add', '--reason-file', '-', '--disposition', '']), ['unplanned', 'rejected'])
            self.assertEqual(suggest(['add', '--disposition', 'planned', '--rea']), [])
            self.assertEqual(suggest(['add', '--reason', 'Captured', '--reason-f']), [])
            self.assertEqual(suggest(['add', '--reason-file', 'capture.md', '--reason']), ['--reason-file'])
            parser = build_parser()
            self.assertNotIn('unplan', COMMANDS)
            self.assertNotIn('reject', COMMANDS)
            self.assertIsNotNone(parser)

    def test_bash_completes_reason_file_paths_with_spaces_and_equals_without_writes(self):
        (self.root / 'reason with spaces.md').write_text('Review rationale')
        script = ('source "$1"; shift; COMP_WORDS=("$@"); COMP_CWORD=$((${#COMP_WORDS[@]}-1)); '
                  '_queuetie_complete; printf "%s\\0" "${COMPREPLY[@]}"')
        for words in (['--reason-file', 'reason'], ['--reason-file=reason']):
            with self.subTest(words=words):
                before = self.files()
                result = subprocess.run(['bash', '--noprofile', '--norc', '-c', script, 'completion',
                    str(ROOT / 'src/queuetie/shell/queuetie.bash'), 'queuetie', 'add',
                    '--disposition', 'unplanned', *words], cwd=self.root,
                    env=dict(os.environ, QUEUETIE_COMPLETION_PYTHON=sys.executable),
                    capture_output=True, timeout=20)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stderr, b'')
                expected = ('' if len(words) == 2 else '--reason-file=') + 'reason with spaces.md'
                self.assertIn(expected.encode(), result.stdout.split(b'\0'))
                self.assertEqual(before, self.files())
