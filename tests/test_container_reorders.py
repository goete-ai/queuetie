"""47.06: reorder sequence, milestone and release declarations natively.

A reorder permutes one kind's declaration blocks among the positions that kind
already holds: blocks keep their bytes, other text never moves, and the preview
shows what changes (strict `next`, the release-ordered forecast, or nothing).
"""
from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import re
import shutil
import tempfile
import unittest

from queuetie.api import ApiError, Project
from queuetie.cli import main
from queuetie.tracker import Tracker


class ReorderCase(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='qt reorders ')
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name).resolve()
        self.root = self.base / 'tracker'
        self.project = Project(self.root)
        self.project.command('initialize')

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

    def apply(self, *args):
        preview = self.cli('reorder', *args, '--dry-run')
        result = self.cli('reorder', *args, '--expected-revision', preview['generation_revision'])
        return preview, result

    def files(self):
        return {p.name: p.read_bytes() for p in self.root.iterdir() if p.is_file()}

    def text(self):
        return (self.root / 'TASKS.md').read_text()

    def blocks(self, kind):
        """{name: block text without trailing line breaks} for one kind."""
        tracker = Tracker(self.root)
        containers = {'sequence': tracker.sequences, 'milestone': tracker.milestones, 'release': tracker.releases}[kind]
        return {n: tracker.catalogue_text[c.start:c.end].rstrip('\r\n') for n, c in containers.items()}

    def outside(self, kind):
        text = self.text()
        for block in self.blocks(kind).values():
            text = text.replace(block, '<block>', 1)
        return re.sub(r'(<block>\s*)+', '<blocks>', text)


class SequenceReorderTests(ReorderCase):
    def setUp(self):
        super().setUp()
        command = self.project.command
        for ident in ('01.01', '02.01'):
            command('add_task', dict(ident=ident, title='Work ' + ident))
        # The 47.01 reproduction: release-v2 is declared before release-v1.
        command('change_sequence', dict(operation='add', ident='release-v2', title='Release two', items=['01.01']))
        command('change_sequence', dict(operation='add', ident='release-v1', title='Release one', items=['02.01']))

    def test_moving_release_v1_first_changes_next_and_the_preview_shows_it(self):
        self.assertEqual(self.cli('next', '--id', json_mode=False).strip(), '01.01')
        saved = self.base / 'before.md'
        shutil.copy(self.root / 'TASKS.md', saved)
        blocks = self.blocks('sequence')
        before = self.files()
        preview = self.cli('reorder', 'release-v1', '--sequence', '--before', 'release-v2', '--dry-run')
        self.assertEqual(self.files(), before)
        self.assertEqual(preview['next'], {'before': '01.01', 'after': '02.01'})
        self.assertEqual(preview['order'], {'kind': 'sequence', 'before': ['release-v2', 'release-v1'],
                                            'after': ['release-v1', 'release-v2']})
        self.assertEqual(preview['strict_order'], {'first_changed': 0, 'before': ['01.01', '02.01'],
                                                   'after': ['02.01', '01.01']})
        self.cli('reorder', 'release-v1', '--sequence', '--before', 'release-v2',
                 '--expected-revision', preview['generation_revision'])
        self.assertEqual(self.cli('next', '--id', json_mode=False).strip(), '02.01')
        self.assertEqual(self.blocks('sequence'), blocks)  # every block byte-identical, only moved
        compared = self.cli('compare', str(saved), expected=1)
        self.assertEqual(compared['sequence_order_changes'],
                         [{'local': ['release-v1', 'release-v2'], 'incoming': ['release-v2', 'release-v1']}])
        self.assertEqual(self.cli('check', '--generated', '--strict-evidence')['result'], 'ok')

    def test_a_stale_review_publishes_nothing(self):
        preview = self.cli('reorder', 'release-v1', '--sequence', '--first', '--dry-run')
        self.project.command('edit_task', dict(ident='01.01', changes=dict(priority=3)))
        before = self.files()
        error = self.cli('reorder', 'release-v1', '--sequence', '--first',
                         '--expected-revision', preview['generation_revision'], expected=2)
        self.assertEqual(error['details']['reason'], 'stale_revision')
        self.assertEqual(self.files(), before)

    def test_an_unchanged_order_writes_nothing(self):
        before = self.files()
        result = self.cli('reorder', 'release-v2', '--sequence', '--first')
        self.assertFalse(result['changed'])
        self.assertEqual(self.files(), before)

    def test_invalid_positions_are_refused_without_writes(self):
        before = self.files()
        cases = (
            (('nope', '--sequence', '--first'), 'unknown_identity'),
            (('release-v1', '--sequence', '--before', 'nope'), 'unknown_identity'),
            (('release-v1', '--sequence', '--after', 'release-v1'), 'invalid_arguments'),
            (('--sequence', '--order', 'release-v1'), 'invalid_arguments'),
            (('--sequence', '--order', 'release-v1,release-v2,release-v1'), 'invalid_arguments'),
            (('release-v1', '--sequence', '--order', 'release-v1,release-v2'), 'invalid_arguments'),
            (('--sequence', '--first'), 'invalid_arguments'),
        )
        for args, code in cases:
            with self.subTest(args=args):
                self.assertEqual(self.cli('reorder', *args, '--dry-run', expected=2)['code'], code)
        self.assertEqual(self.cli('reorder', 'release-v1', '--first', expected=2)['code'], 'invalid_arguments')
        self.assertEqual(self.files(), before)

    def test_change_reports_name_the_moved_declarations(self):
        snapshot = self.project.capture()
        self.apply('release-v1', '--sequence', '--first')
        rows = [r for r in self.project.changes(snapshot).data['containers'] if r['kind'] == 'sequence']
        self.assertEqual(sorted((r['name'], r['change'], r['position']['old'], r['position']['new']) for r in rows),
                         [('release-v1', 'reordered', 1, 0), ('release-v2', 'reordered', 0, 1)])

    def test_python_api_matches_the_cli(self):
        api = self.project.command('reorder_containers', dict(container='sequence', name='release-v1', first=True),
                                   dry_run=True).data
        cli = self.cli('reorder', 'release-v1', '--sequence', '--first', '--dry-run')
        for key in ('order', 'next', 'strict_order', 'revision', 'changed'):
            self.assertEqual(api[key], cli[key], key)
        self.project.command('reorder_containers', dict(container='sequence', order=['release-v1', 'release-v2']),
                             expected_revision=self.project.capture().revision)
        self.assertEqual(list(Tracker(self.root).sequences), ['release-v1', 'release-v2'])


class InterleavedReorderTests(ReorderCase):
    """Blocks of several kinds interleave; only the reordered kind's blocks move."""

    def setUp(self):
        super().setUp()
        command = self.project.command
        for ident in ('01.01', '01.02', '01.03', '02.01', '02.02', 'G41.1', 'G42.1', 'G51.1', 'G52.1'):
            command('add_task', dict(ident=ident, title='Work ' + ident))
        command('change_sequence', dict(operation='add', ident='a', title='A', items=['01.01'], description='Alpha.'))
        command('change_milestone', dict(operation='add', ident='m1', title='M1', items=['01.02'], gate='G41.1',
                                         convert_gate=True))
        command('change_sequence', dict(operation='add', ident='b', title='B', items=['01.03']))
        command('change_release', dict(operation='add', ident='r1', title='R1', gate='G51.1', convert_gate=True,
                                       commitments=[{'milestone': 'm1'}], requires=['milestone:m1:acceptance']))
        command('change_milestone', dict(operation='add', ident='m2', title='M2', items=['02.01'], gate='G42.1',
                                         convert_gate=True))
        command('change_release', dict(operation='add', ident='r2', title='R2', gate='G52.1', convert_gate=True,
                                       commitments=[{'milestone': 'm2'}], requires=['milestone:m2:acceptance']))
        command('change_sequence', dict(operation='add', ident='c', title='C', items=['02.02']))
        # The last block ends the file without a blank line; moving it must keep the file parseable.
        tasks = self.root / 'TASKS.md'
        tasks.write_bytes(tasks.read_bytes().rstrip(b'\n') + b'\n')
        command('sync')

    def test_an_order_permutes_only_that_kinds_blocks(self):
        blocks, outside = self.blocks('sequence'), self.outside('sequence')
        others = (self.blocks('milestone'), self.blocks('release'))
        self.apply('--sequence', '--order', 'c,a,b')
        tracker = Tracker(self.root)
        self.assertEqual(list(tracker.sequences), ['c', 'a', 'b'])
        self.assertEqual(self.blocks('sequence'), blocks)
        self.assertEqual(self.outside('sequence'), outside)
        self.assertEqual((self.blocks('milestone'), self.blocks('release')), others)
        self.assertEqual((list(tracker.milestones), list(tracker.releases)), (['m1', 'm2'], ['r1', 'r2']))
        self.assertEqual(tracker.sequences['a'].description, 'Alpha.')
        self.assertEqual(self.cli('check', '--generated', '--strict-evidence')['result'], 'ok')

    def test_first_last_and_after_positions(self):
        self.apply('a', '--sequence', '--last')
        self.assertEqual(list(Tracker(self.root).sequences), ['b', 'c', 'a'])
        self.apply('b', '--sequence', '--after', 'c')
        self.assertEqual(list(Tracker(self.root).sequences), ['c', 'b', 'a'])
        self.assertEqual(self.cli('check', '--generated', '--strict-evidence')['result'], 'ok')

    def test_a_milestone_reorder_is_presentation_only(self):
        preview, _ = self.apply('m2', '--milestone', '--first')
        self.assertTrue(preview['presentation_only'])
        self.assertNotIn('next', preview)
        self.assertEqual(list(Tracker(self.root).milestones), ['m2', 'm1'])
        self.assertEqual(Tracker(self.root).releases['r1'].commitments, ({'milestone': 'm1'},))

    def test_a_release_reorder_previews_the_release_ordered_forecast(self):
        default = self.cli('reorder', 'r2', '--release', '--first', '--dry-run')
        self.assertIn('ranking is unaffected', default['forecast']['note'])
        config = self.root / 'queuetie.toml'
        config.write_text(config.read_text() + '\n[planning]\norder = "release"\n')
        self.cli('sync')
        before_plan = [row['tasks'] for row in self.cli('plan', '--next', '3')['forecast']]
        preview, _ = self.apply('r2', '--release', '--first')
        forecast = preview['forecast']
        self.assertEqual(forecast['order'], 'release')
        self.assertEqual((forecast['ranks']['before'], forecast['ranks']['after']), ({'r1': 0, 'r2': 1}, {'r2': 0, 'r1': 1}))
        self.assertNotEqual(forecast['head']['before'], forecast['head']['after'])
        self.assertIn('02.01', str(forecast['head']['after'][0]))
        after_plan = [row['tasks'] for row in self.cli('plan', '--next', '3')['forecast']]
        self.assertNotEqual(before_plan, after_plan)
        self.assertEqual(self.cli('check', '--generated', '--strict-evidence')['result'], 'ok')

    def test_human_output_names_the_effect(self):
        human = self.cli('reorder', 'm2', '--milestone', '--first', '--dry-run', json_mode=False)
        self.assertIn('Would set milestone order: m2, m1.', human)
        self.assertIn('presentation only', human)


class BulkReorderTests(ReorderCase):
    def setUp(self):
        super().setUp()
        command = self.project.command
        for ident in ('01.01', '02.01', '03.01'):
            command('add_task', dict(ident=ident, title='Work ' + ident))
        command('change_sequence', dict(operation='add', ident='second', title='Second', items=['01.01']))
        command('change_sequence', dict(operation='add', ident='first', title='First', items=['02.01']))

    def request(self, *rows, key='bulk:reorder'):
        return dict(schema_version=1, request_id=key, operations=list(rows))

    def test_a_leading_reorder_publishes_with_the_rest_of_the_request(self):
        raw = self.request(dict(kind='reorder', container='sequence', name='first', before='second'),
                           dict(kind='edit', target='03.01', changes=dict(priority=4)))
        preview = self.project.preview(raw).data
        self.assertEqual(preview['reorders'], [{'container': 'sequence', 'order': ['first', 'second']}])
        self.project.apply(raw, expected_revision=preview['revision'])
        tracker = Tracker(self.root)
        self.assertEqual(list(tracker.sequences), ['first', 'second'])
        self.assertEqual(tracker.tasks['03.01'].metadata['priority'], 4)
        self.assertEqual(self.cli('check', '--generated', '--strict-evidence')['result'], 'ok')
        self.assertTrue(self.project.apply(raw, expected_revision=preview['revision']).already_applied)

    def test_a_rename_then_a_reorder_by_the_new_names(self):
        raw = self.request(dict(kind='rename', renames=[{'kind': 'sequence', 'from': 'first', 'to': 'one'}]),
                           dict(kind='reorder', container='sequence', order=['one', 'second']))
        self.project.apply(raw, expected_revision=self.project.preview(raw).revision)
        self.assertEqual(list(Tracker(self.root).sequences), ['one', 'second'])

    def test_an_interrupted_rename_and_reorder_recover_once(self):
        from unittest import mock
        from queuetie.operations import change_state
        from queuetie.storage import atomic_write
        raw = self.request(dict(kind='rename', renames=[{'kind': 'sequence', 'from': 'first', 'to': 'one'}]),
                           dict(kind='reorder', container='sequence', name='one', first=True), key='bulk:interrupted')
        revision = self.project.preview(raw).revision
        calls = []
        def write(target, text):
            calls.append(target)
            atomic_write(target, text)
            if len(calls) == 2:
                raise OSError('injected after replace')
        with mock.patch('queuetie.operations.atomic_write', side_effect=write), self.assertRaises(ApiError):
            self.project.apply(raw, expected_revision=revision)
        change_state(self.root, 'sync')
        tracker = Tracker(self.root)
        self.assertIsNone(tracker.state['pending_transfer'])
        self.assertEqual(list(tracker.sequences), ['one', 'second'])
        self.assertEqual(len([e for e in tracker.state['scope_history']['events'] if e['change'] == 'renamed']), 1)
        self.assertEqual(self.cli('check', '--generated', '--strict-evidence')['result'], 'ok')
        self.assertTrue(self.project.apply(raw, expected_revision=revision).already_applied)

    def test_a_reorder_after_another_operation_is_refused(self):
        raw = self.request(dict(kind='edit', target='03.01', changes=dict(priority=4)),
                           dict(kind='reorder', container='sequence', name='first', first=True))
        with self.assertRaises(ApiError) as caught:
            self.project.preview(raw)
        self.assertEqual(caught.exception.details.get('reason'), 'unsupported_combination')


if __name__ == '__main__':
    unittest.main()
