"""47.08: a release declares its version as data.

The optional `version` sits in release metadata beside commitments, gate and
start barriers. Views, reports and member status show it; the release editor and
bulk requests change it with previews and review tokens; it joins the acceptance
contract only when declared, so releases without one behave exactly as before.
"""
from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from queuetie.api import ApiError, Project
from queuetie.cli import main
from queuetie.tracker import Tracker


class ReleaseVersionCase(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='qt release versions ')
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name).resolve()
        self.root = self.base / 'tracker'
        self.project = Project(self.root)
        command = self.project.command
        command('initialize')
        for ident in ('01.01', '01.02', '01.03', 'G41.1', 'G42.1', 'G51.1', 'G52.1', 'G53.1'):
            command('add_task', dict(ident=ident, title='Work ' + ident))
        command('change_milestone', dict(operation='add', ident='m1', title='M1', items=['01.01'], gate='G41.1',
                                         convert_gate=True))
        command('change_release', dict(operation='add', ident='r1', title='First release', gate='G51.1',
                                       convert_gate=True, commitments=[{'milestone': 'm1'}],
                                       requires=['milestone:m1:acceptance'], version='2.1.0'))
        command('change_milestone', dict(operation='add', ident='m2', title='M2', items=['01.02'], gate='G42.1',
                                         convert_gate=True))
        command('change_release', dict(operation='add', ident='r2', title='Second release', gate='G52.1',
                                       convert_gate=True, commitments=[{'milestone': 'm2'}],
                                       requires=['milestone:m2:acceptance']))

    def cli(self, *args, expected=0, json_mode=True):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            try:
                code = main(['--root', str(self.root), *args, *(['--json'] if json_mode else [])])
            except SystemExit as error:
                code = error.code
        self.assertEqual(code, expected, out.getvalue() + err.getvalue())
        if not json_mode:
            return out.getvalue()
        envelope = json.loads(out.getvalue() if expected in (0, 1) else err.getvalue())
        return envelope['data'] if expected in (0, 1) else envelope['error']

    def files(self):
        return {p.name: p.read_bytes() for p in self.root.iterdir() if p.is_file()}


class ReleaseVersionTests(ReleaseVersionCase):
    def test_a_declared_version_round_trips_through_sync_and_checks(self):
        text = (self.root / 'TASKS.md').read_text()
        self.assertIn('"version": "2.1.0"', text)
        self.assertEqual(Tracker(self.root).releases['r1'].version, '2.1.0')
        self.assertIsNone(Tracker(self.root).releases['r2'].version)
        self.cli('sync')
        self.assertEqual((self.root / 'TASKS.md').read_text(), text)
        self.assertEqual(self.cli('check', '--generated', '--strict-evidence')['result'], 'ok')

    def test_a_release_without_a_version_is_written_exactly_as_before(self):
        text = (self.root / 'TASKS.md').read_text()
        self.assertIn('<!-- release: {"commitments": [{"milestone": "m2"}], "gate": "G52.1"} -->', text)
        status = self.cli('status', 'r2', '--release')
        self.assertNotIn('version', status)
        self.assertNotIn('release_versions', self.cli('status', '01.02'))

    def test_compare_reports_a_version_change(self):
        incoming = self.base / 'incoming.md'
        incoming.write_text((self.root / 'TASKS.md').read_text().replace('"version": "2.1.0"', '"version": "2.2.0"'))
        result = self.cli('compare', str(incoming), expected=1)
        change, = result['release_changes']
        self.assertEqual((change['release'], change['local']['version'], change['incoming']['version']),
                         ('r1', '2.1.0', '2.2.0'))
        same = self.base / 'same.md'
        shutil.copy(self.root / 'TASKS.md', same)
        self.assertEqual(self.cli('compare', str(same))['release_changes'], [])

    def test_views_reports_and_member_status_show_the_version(self):
        self.assertEqual(self.cli('status', 'r1', '--release')['version'], '2.1.0')
        delivery = self.cli('status', '--delivery')
        self.assertEqual([r.get('version') for r in delivery['releases']], ['2.1.0', None])
        roadmap = self.cli('status', '--roadmap')
        self.assertEqual([r.get('version') for r in roadmap['releases']], ['2.1.0', None])
        human = self.cli('status', '--roadmap', json_mode=False)
        self.assertIn('Version 2.1.0.', human)
        member = self.cli('status', '01.01')
        self.assertEqual(member['release_versions'], [{'release': 'r1', 'title': 'First release', 'version': '2.1.0'}])
        self.assertEqual(self.cli('status', 'G51.1')['release_versions'][0]['version'], '2.1.0')
        self.assertIn('Release r1 — First release: version 2.1.0', self.cli('status', '01.01', json_mode=False))

    def test_generated_views_show_the_version(self):
        config = self.root / 'queuetie.toml'
        config.write_text(config.read_text() + '\n[views]\nroadmap = "ROADMAP.md"\ndelivery = "DELIVERY.md"\n')
        self.cli('sync')
        roadmap = (self.root / 'ROADMAP.md').read_text()
        # Generated pages show authored text as code; the human report shows it plainly.
        self.assertIn('## Release r1 — <code>First release</code>\n\nVersion <code>2.1.0</code>.', roadmap)
        self.assertNotIn('Version', roadmap.split('## Release r2', 1)[1].split('## Milestones in no release')[0])
        self.assertIn('| r1 (version 2.1.0) |', (self.root / 'DELIVERY.md').read_text())
        self.assertIn('| r2 |', (self.root / 'DELIVERY.md').read_text())
        config.write_text(config.read_text().replace('roadmap = "ROADMAP.md"',
                                                     'roadmap = "ROADMAP.md"\nroadmap_filters = { split = "release" }'))
        self.cli('sync')
        index = (self.root / 'ROADMAP.md').read_text()  # the index; pages live in ROADMAP/
        self.assertIn('<code>First release</code> (version <code>2.1.0</code>) — implementation', index)
        self.assertEqual(self.cli('check', '--generated', '--strict-evidence')['result'], 'ok')

    def test_the_release_editor_previews_applies_and_clears_a_version(self):
        before = self.files()
        preview = self.cli('edit', 'r2', '--release', '--release-version', 'v3 (beta)', '--dry-run')
        self.assertEqual(self.files(), before)
        self.assertEqual(preview['releases']['r2']['after']['version'], 'v3 (beta)')
        self.assertNotIn('version', preview['releases']['r2']['before'])
        self.cli('edit', 'r2', '--release', '--release-version', 'v3 (beta)', '--expected-revision', preview['revision'])
        self.assertEqual(Tracker(self.root).releases['r2'].version, 'v3 (beta)')
        self.cli('edit', 'r2', '--release', '--release-version', '')
        self.assertIsNone(Tracker(self.root).releases['r2'].version)
        self.assertIn('<!-- release: {"commitments": [{"milestone": "m2"}], "gate": "G52.1"} -->',
                      (self.root / 'TASKS.md').read_text())

    def test_invalid_versions_are_refused_without_writes(self):
        before = self.files()
        for value in (' ', '1.0\n2.0', ' 1.0', 'x' * 201, 'bell\a'):
            with self.subTest(value=value):
                error = self.cli('edit', 'r2', '--release', '--release-version', value, '--dry-run', expected=2)
                self.assertEqual(error['code'], 'invalid_arguments')
        error = self.cli('edit', '01.01', '--release-version', '1.0', expected=2)
        self.assertEqual(error['code'], 'invalid_arguments')
        self.assertEqual(self.files(), before)
        tasks = self.root / 'TASKS.md'
        tasks.write_text(tasks.read_text().replace('"version": "2.1.0"', '"version": ""'))
        with self.assertRaises(ApiError):
            self.project.capture()

    def test_an_accepted_release_needs_reopening_before_its_version_changes(self):
        for ident, message in (('01.01', 'Built.'), ('G41.1', 'Accept m1.'), ('G51.1', 'Accept r1 2.1.0.')):
            self.cli('done', ident, '-m', message)
        record = Tracker(self.root)
        self.assertEqual(self.cli('status', 'r1', '--release')['acceptance']['state'], 'accepted')
        contract = [r for r in self.cli('status', 'r1', '--release')['acceptance_history']][-1]['snapshot']['scope']['release']
        self.assertEqual(contract['version'], '2.1.0')
        del record
        before = self.files()
        error = self.cli('edit', 'r1', '--release', '--release-version', '2.1.1', '--dry-run', expected=2)
        self.assertEqual(error['details']['reason'], 'completed_claims')
        self.assertEqual(self.files(), before)
        self.cli('reopen', 'G51.1', '--reason', 'Ship as 2.1.1.')
        self.cli('edit', 'r1', '--release', '--release-version', '2.1.1')
        self.cli('done', 'G51.1', '-m', 'Accept r1 2.1.1.')
        self.assertEqual(self.cli('check', '--generated', '--strict-evidence')['result'], 'ok')

    def test_acceptance_without_a_version_keeps_its_contract(self):
        for ident, message in (('01.02', 'Built.'), ('G42.1', 'Accept m2.'), ('G52.1', 'Accept r2.')):
            self.cli('done', ident, '-m', message)
        status = self.cli('status', 'r2', '--release')
        self.assertEqual(status['acceptance']['state'], 'accepted')
        contract = status['acceptance_history'][-1]['snapshot']['scope']['release']
        self.assertEqual(set(contract), {'id', 'description', 'commitments', 'coverage'})
        self.assertEqual(self.cli('check', '--generated', '--strict-evidence')['result'], 'ok')

    def test_bulk_requests_set_and_validate_versions(self):
        request = dict(schema_version=1, request_id='versions:1', operations=[
            dict(kind='release', operation='edit', id='r2', fields=dict(version='4.0.0'))])
        self.project.apply(request, expected_revision=self.project.preview(request).revision)
        self.assertEqual(Tracker(self.root).releases['r2'].version, '4.0.0')
        bad = dict(schema_version=1, request_id='versions:2', operations=[
            dict(kind='release', operation='edit', id='r2', fields=dict(version='two\nlines'))])
        with self.assertRaises(ApiError) as caught:
            self.project.preview(bad)
        self.assertEqual(caught.exception.code, 'invalid_arguments')

    def test_the_roadmap_names_an_uncovered_task_commitment(self):
        self.project.command('change_release', dict(operation='add', ident='r3', title='Third', gate='G53.1',
                                                    convert_gate=True, commitments=[{'task': '01.03'}]))
        human = self.cli('status', '--roadmap', json_mode=False)
        self.assertIn('Commitments not covered by the release gate: task 01.03.', human)

    def test_a_start_barrier_edit_keeps_the_version(self):
        # `prerequisites release:NAME:start` re-serializes the release declaration (found in 47.07).
        preview = self.cli('prerequisites', 'release:r1:start', '--requires', 'task:01.03:completion', '--dry-run')
        self.cli('prerequisites', 'release:r1:start', '--requires', 'task:01.03:completion',
                 '--expected-revision', preview['revision'])
        release = Tracker(self.root).releases['r1']
        self.assertEqual((release.version, release.start_barrier), ('2.1.0', {'requires': ['task:01.03:completion']}))

    def test_a_renamed_release_keeps_its_version(self):
        preview = self.cli('rename', '--release', 'r1=first', '--dry-run')
        self.cli('rename', '--release', 'r1=first', '--expected-revision', preview['generation_revision'])
        self.assertEqual(Tracker(self.root).releases['first'].version, '2.1.0')


if __name__ == '__main__':
    unittest.main()
