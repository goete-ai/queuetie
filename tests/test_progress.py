"""Opt-in progress phases (46.04): CLI --progress and the Python API's progress callback."""
import contextlib
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from queuetie import cli, storage
from queuetie.api import ApiError, Project
from queuetie.progress import PHASES

ENDS = ('finished', 'failed', 'interrupted')


def build(root):
    project = Project(root.resolve())
    project.command('initialize')
    config = root / 'queuetie.toml'
    config.write_text(config.read_text() + '\n[views]\nroadmap = "Roadmap.md"\n')
    for index in range(1, 5):
        project.command('add_task', dict(ident=f'01.0{index}', title=f'Task {index}'))
    project.command('sync')
    return project


def run(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = cli.main(argv)
    return code, out.getvalue(), err.getvalue()


def events(stderr):
    """Progress lines first, then any failure envelope (pretty-printed JSON)."""
    lines = stderr.splitlines()
    count = next((i for i, line in enumerate(lines) if not line.startswith('{"')), len(lines))
    return [json.loads(line) for line in lines[:count]], '\n'.join(lines[count:])


class ProgressTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory(prefix='qt 46.04 progress ')
        self.base = Path(self.folder.name) / 'base'
        build(self.base)

    def tearDown(self):
        self.folder.cleanup()

    def copy(self, name):
        root = Path(self.folder.name) / name
        shutil.copytree(self.base, root)
        return root.resolve()

    def assertWellFormed(self, received):
        self.assertTrue(received)
        self.assertEqual([e['sequence'] for e in received], list(range(1, len(received) + 1)))
        self.assertEqual({e['event'] for e in received}, {'progress'})
        self.assertLessEqual({e['phase'] for e in received}, set(PHASES))
        elapsed = [e['elapsed_seconds'] for e in received]
        self.assertEqual(elapsed, sorted(elapsed))
        # Phases never overlap: each start is followed by its own end.
        for start, end in zip(received[::2], received[1::2]):
            self.assertEqual((start['status'], end['phase']), ('started', start['phase']))
            self.assertIn(end['status'], ENDS)
            self.assertGreaterEqual(end['duration_seconds'], 0)
            self.assertNotIn('duration_seconds', start)

    def phases(self, received):
        return [e['phase'] for e in received if e['status'] == 'started']

    def test_cli_mutation_reports_ordered_phases_and_unchanged_stdout(self):
        plain, progress = self.copy('plain'), self.copy('progress')
        argv = ['edit', '01.02', '--priority', '7', '--json']
        code, out, err = run(['--root', str(plain), *argv])
        self.assertEqual((code, err), (0, ''))
        code, progress_out, progress_err = run(['--root', str(progress), *argv, '--progress'])
        self.assertEqual(code, 0)
        self.assertEqual(progress_out.replace(str(progress), str(plain)), out)
        received, rest = events(progress_err)
        self.assertEqual(rest, '')
        self.assertWellFormed(received)
        phases = self.phases(received)
        self.assertEqual(phases[0], 'validation')
        # Views render before anything is written; authoritative files precede generated views.
        self.assertEqual(phases[-3:], ['rendering', 'publication', 'views'])
        self.assertEqual({e['status'] for e in received if e['status'] != 'started'}, {'finished'})
        for name in ('TASKS.md', 'task-state.json', 'TODO.md', 'Roadmap.md'):
            self.assertEqual((plain / name).read_bytes(), (progress / name).read_bytes(), name)

    def test_cli_dry_run_reports_its_report_phase_and_writes_nothing(self):
        root = self.copy('preview')
        before = {p.name: p.read_bytes() for p in root.iterdir() if p.is_file()}
        argv = ['--root', str(root), 'edit', '01.02', '--priority', '7', '--dry-run', '--json']
        code, out, err = run(argv)
        code2, out2, err2 = run([*argv, '--progress'])
        self.assertEqual((code, code2, err), (0, 0, ''))
        self.assertEqual(out2, out)
        received, _ = events(err2)
        self.assertWellFormed(received)
        self.assertIn('report', self.phases(received))
        self.assertNotIn('publication', self.phases(received))
        self.assertEqual({p.name: p.read_bytes() for p in root.iterdir() if p.is_file()}, before)

    def test_cli_error_keeps_its_failure_envelope(self):
        root = self.copy('error')
        argv = ['--root', str(root), 'edit', '99.99', '--priority', '3', '--json']
        code, out, err = run(argv)
        code2, out2, err2 = run([*argv, '--progress'])
        self.assertEqual((code, code2, out, out2), (2, 2, '', ''))
        received, envelope = events(err2)
        self.assertWellFormed(received)
        self.assertEqual(envelope + '\n', err)
        self.assertEqual(json.loads(envelope)['error']['code'], 'unknown_identity')

    def test_cli_interruption_reports_the_interrupted_phase_then_the_envelope(self):
        root = self.copy('interrupted')
        def interrupt(path, text):
            raise KeyboardInterrupt
        with mock.patch.object(storage, 'atomic_write', side_effect=interrupt), \
             mock.patch('queuetie.operations.atomic_write', side_effect=interrupt):
            code, out, err = run(['--root', str(root), 'edit', '01.02', '--priority', '7', '--json', '--progress'])
        self.assertEqual((code, out), (130, ''))
        received, envelope = events(err)
        self.assertWellFormed(received)
        self.assertEqual((received[-1]['phase'], received[-1]['status']), ('publication', 'interrupted'))
        self.assertEqual(json.loads(envelope)['error']['code'], 'interrupted')

    def test_cli_without_progress_writes_no_progress(self):
        root = self.copy('quiet')
        code, out, err = run(['--root', str(root), 'note', '01.01', '--message', 'Quiet.', '--json'])
        self.assertEqual((code, err), (0, ''))
        self.assertTrue(json.loads(out)['ok'])

    def test_api_command_and_bulk_apply_report_phases_with_identical_results(self):
        plain, progress = Project(self.copy('api-plain')), Project(self.copy('api-progress'))
        received = []
        a = plain.command('edit_task', dict(ident='01.03', changes=dict(priority=9)))
        b = progress.command('edit_task', dict(ident='01.03', changes=dict(priority=9)), progress=received.append)
        self.assertEqual(json.dumps(b.data, sort_keys=True).replace(progress.root, plain.root),
                         json.dumps(a.data, sort_keys=True))
        self.assertWellFormed(received)
        self.assertEqual(self.phases(received)[-3:], ['rendering', 'publication', 'views'])
        request = dict(schema_version=1, request_id='progress.bulk',
                       operations=[dict(kind='edit', target='01.04', changes=dict(description='Bulk edit.'))])
        bulk = []
        preview = progress.preview(request, progress=bulk.append)
        self.assertEqual(self.phases(bulk), ['validation', 'report'])
        bulk.clear()
        result = progress.apply(request, expected_revision=preview.revision, progress=bulk.append)
        self.assertTrue(result.changed)
        self.assertWellFormed(bulk)
        phases = self.phases(bulk)
        self.assertIn('report', phases)
        # The result then checks its generated views for staleness.
        last = {name: len(phases) - 1 - phases[::-1].index(name) for name in ('publication', 'views')}
        self.assertLess(last['publication'], last['views'])
        other = plain.apply(request, expected_revision=plain.preview(request).revision)
        self.assertEqual((sorted(other.data), other.publication), (sorted(result.data), result.publication))

    def test_api_progress_must_be_callable_and_cannot_change_the_outcome(self):
        project = Project(self.copy('api-checks'))
        with self.assertRaises(ApiError) as caught:
            project.command('note_task', dict(ident='01.01', message='x'), progress='stderr')
        self.assertEqual(caught.exception.code, 'invalid_arguments')
        def broken(event):
            raise RuntimeError('receiver failed')
        result = project.command('note_task', dict(ident='01.01', message='Kept.'), progress=broken)
        self.assertTrue(result.changed)
        with self.assertRaises(ApiError) as caught:
            project.command('edit_task', dict(ident='99.99', changes=dict(priority=1)), progress=lambda e: None)
        self.assertEqual(caught.exception.code, 'unknown_identity')


if __name__ == '__main__':
    unittest.main()
