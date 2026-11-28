"""47.07: insert a release into a release chain with `reorder --chain`.

Chain links are start barriers or member and gate edges naming the previous
release's acceptance (typed) or its gate ID. Insertion rewires the moved
release and its old and new neighbours in one final graph, keeping each link's
form and spelling, and refuses branching chains.
"""
from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import tempfile
import unittest

from queuetie.api import ApiError, Project
from queuetie.cli import main
from queuetie.tracker import Tracker


class ChainCase(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='qt release chains ')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve() / 'tracker'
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

    def insert(self, *args):
        preview = self.cli('reorder', *args, '--release', '--chain', '--dry-run')
        self.cli('reorder', *args, '--release', '--chain', '--expected-revision', preview['generation_revision'])
        return preview

    def files(self):
        return {p.name: p.read_bytes() for p in self.root.iterdir() if p.is_file()}

    def waits(self):
        """{release: the releases it waits for}, from the chain links in the current catalogue."""
        from queuetie.release_chains import links
        result = {}
        for entry in links(Tracker(self.root)):
            result.setdefault(entry['release'], set()).add(entry['target'])
        return {name: sorted(targets) for name, targets in result.items()}


class BarrierChainTests(ChainCase):
    """r1 -> r2 -> r3 linked by release start barriers; r1b stands alone."""

    def setUp(self):
        super().setUp()
        command = self.project.command
        for ident in ('G51.1', 'G52.1', 'G53.1', 'G54.1', 'G55.1'):
            command('add_task', dict(ident=ident, title='Gate ' + ident))
        command('change_release', dict(operation='add', ident='r1', title='R1', gate='G51.1', convert_gate=True))
        command('change_release', dict(operation='add', ident='r2', title='R2', gate='G52.1', convert_gate=True,
                                       start_requires=['release:r1:acceptance']))
        command('change_release', dict(operation='add', ident='r3', title='R3', gate='G53.1', convert_gate=True,
                                       start_requires=['release:r2:acceptance']))
        command('change_release', dict(operation='add', ident='r1b', title='R1b', gate='G54.1', convert_gate=True))

    def test_inserting_r1b_after_r1_rewires_r2_and_links_r1b(self):
        before = self.files()
        preview = self.cli('reorder', 'r1b', '--release', '--after', 'r1', '--chain', '--dry-run')
        self.assertEqual(self.files(), before)
        self.assertEqual(preview['chain'], {'release': 'r1b', 'left': 'r1', 'right': 'r2',
                                            'previous': {'left': None, 'right': None}})
        self.assertEqual(sorted((c['dependent'], c['relation'], c['removed'], c['added']) for c in preview['edge_changes']),
                         [('release:r1b:start', 'requires', [], ['release:r1:acceptance']),
                          ('release:r2:start', 'requires', ['release:r1:acceptance'], ['release:r1b:acceptance'])])
        self.assertEqual(preview['prerequisite_edits'], {'edits': [
            {'dependent': 'release:r2:start', 'requires': ['release:r1b:acceptance']},
            {'dependent': 'release:r1b:start', 'requires': ['release:r1:acceptance']}]})
        self.assertEqual(preview['order']['after'], ['r1', 'r1b', 'r2', 'r3'])
        self.cli('reorder', 'r1b', '--release', '--after', 'r1', '--chain',
                 '--expected-revision', preview['generation_revision'])
        self.assertEqual(self.waits(), {'r1b': ['r1'], 'r2': ['r1b'], 'r3': ['r2']})
        self.assertEqual(list(Tracker(self.root).releases), ['r1', 'r1b', 'r2', 'r3'])
        self.assertEqual(self.cli('check', '--generated', '--strict-evidence')['result'], 'ok')

    def test_moving_a_release_closes_its_old_gap(self):
        self.insert('r2', '--after', 'r3')
        self.assertEqual(self.waits(), {'r3': ['r1'], 'r2': ['r3']})
        self.assertEqual(list(Tracker(self.root).releases), ['r1', 'r3', 'r2', 'r1b'])
        self.insert('r3', '--after', 'r1')  # already there: nothing to rewire
        self.assertEqual(self.waits(), {'r3': ['r1'], 'r2': ['r3']})

    def test_inserting_before_the_head_makes_the_release_the_new_head(self):
        self.insert('r1b', '--before', 'r1')
        self.assertEqual(self.waits(), {'r1': ['r1b'], 'r2': ['r1'], 'r3': ['r2']})
        self.assertEqual(list(Tracker(self.root).releases), ['r1b', 'r1', 'r2', 'r3'])

    def test_a_gate_id_names_its_release(self):
        preview = self.cli('reorder', 'r1b', '--release', '--after', 'G51.1', '--chain', '--dry-run')
        self.assertEqual(preview['chain']['left'], 'r1')

    def test_a_branching_chain_is_refused_with_its_links(self):
        self.project.command('add_task', dict(ident='G56.1', title='Gate'))
        self.project.command('change_release', dict(operation='add', ident='r2x', title='R2x', gate='G56.1',
                                                    convert_gate=True, start_requires=['release:r1:acceptance']))
        before = self.files()
        error = self.cli('reorder', 'r1b', '--release', '--after', 'r1', '--chain', '--dry-run', expected=2)
        self.assertEqual(error['details']['reason'], 'ambiguous_chain')
        self.assertEqual(error['details']['releases'], ['r2', 'r2x'])
        self.assertEqual({(row['release'], row['target']) for row in error['details']['links']},
                         {('r2', 'r1'), ('r2x', 'r1')})
        self.assertEqual(self.files(), before)

    def test_a_stale_review_publishes_nothing(self):
        preview = self.cli('reorder', 'r1b', '--release', '--after', 'r1', '--chain', '--dry-run')
        self.project.command('change_release', dict(operation='edit', ident='r3', title='Third'))
        before = self.files()
        error = self.cli('reorder', 'r1b', '--release', '--after', 'r1', '--chain',
                         '--expected-revision', preview['generation_revision'], expected=2)
        self.assertEqual(error['details']['reason'], 'stale_revision')
        self.assertEqual(self.files(), before)

    def test_chain_needs_a_release_and_a_neighbour(self):
        self.assertEqual(self.cli('reorder', 'r1b', '--release', '--first', '--chain', '--dry-run', expected=2)['code'],
                         'invalid_arguments')
        self.assertEqual(self.cli('reorder', 'r1b', '--release', '--after', 'nope', '--chain', '--dry-run',
                                  expected=2)['code'], 'unknown_identity')

    def test_bulk_requests_insert_into_a_chain(self):
        raw = dict(schema_version=1, request_id='bulk:chain', operations=[
            dict(kind='reorder', container='release', name='r1b', after='r1', chain=True)])
        preview = self.project.preview(raw).data
        self.assertEqual(preview['reorders'][0]['chain']['right'], 'r2')
        self.project.apply(raw, expected_revision=preview['revision'])
        self.assertEqual(self.waits(), {'r1b': ['r1'], 'r2': ['r1b'], 'r3': ['r2']})
        self.assertTrue(self.project.apply(raw, expected_revision=preview['revision']).already_applied)


class MemberGateChainTests(ChainCase):
    """r1 -> r2 -> r3 linked through members and gates, by gate ID and typed reference."""

    def setUp(self):
        super().setUp()
        command = self.project.command
        for ident in ('01.01', '02.01', '03.01', '04.01', 'G41.1', 'G42.1', 'G43.1', 'G44.1',
                      'G51.1', 'G52.1', 'G53.1', 'G54.1'):
            command('add_task', dict(ident=ident, title='Work ' + ident))
        for n, task in enumerate(('01.01', '02.01', '03.01', '04.01'), start=1):
            command('change_milestone', dict(operation='add', ident=f'm{n}', title=f'M{n}', items=[task],
                                             gate=f'G4{n}.1', convert_gate=True))
        command('change_release', dict(operation='add', ident='r1', title='R1', gate='G51.1', convert_gate=True,
                                       commitments=[{'milestone': 'm1'}], requires=['milestone:m1:acceptance']))
        command('change_release', dict(operation='add', ident='r2', title='R2', gate='G52.1', convert_gate=True,
                                       commitments=[{'milestone': 'm2'}], requires=['milestone:m2:acceptance', 'G51.1']))
        command('change_release', dict(operation='add', ident='r3', title='R3', gate='G53.1', convert_gate=True,
                                       commitments=[{'milestone': 'm3'}], requires=['milestone:m3:acceptance']))
        command('change_release', dict(operation='add', ident='r1b', title='R1b', gate='G54.1', convert_gate=True,
                                       commitments=[{'milestone': 'm4'}], requires=['milestone:m4:acceptance']))
        command('edit_task', dict(ident='02.01', changes=dict(after=['G51.1'])))
        command('edit_task', dict(ident='03.01', changes=dict(after=['release:r2:acceptance'])))

    def test_member_and_gate_links_keep_their_form(self):
        self.assertEqual(self.waits(), {'r2': ['r1'], 'r3': ['r2']})
        preview = self.insert('r1b', '--after', 'r1')
        tracker = Tracker(self.root)
        # r2's member and gate edges now name r1b's gate, as gate IDs; r1b gains the barrier form.
        self.assertEqual(tracker.tasks['02.01'].metadata['after'], ['G54.1'])
        self.assertEqual(tracker.tasks['G52.1'].metadata['requires'], ['milestone:m2:acceptance', 'G54.1'])
        self.assertEqual(tracker.releases['r1b'].start_barrier, {'requires': ['release:r1:acceptance']})
        self.assertEqual(tracker.tasks['03.01'].metadata['after'], ['release:r2:acceptance'])  # untouched
        self.assertEqual(self.waits(), {'r1b': ['r1'], 'r2': ['r1b'], 'r3': ['r2']})
        self.assertEqual({c['dependent'] for c in preview['edge_changes']}, {'02.01', 'G52.1', 'release:r1b:start'})
        self.assertEqual(self.cli('check', '--generated', '--strict-evidence')['result'], 'ok')

    def test_typed_member_links_follow_a_moved_release(self):
        self.insert('r3', '--after', 'r1')
        tracker = Tracker(self.root)
        self.assertEqual(tracker.tasks['03.01'].metadata['after'], ['release:r1:acceptance'])  # typed stays typed
        self.assertEqual(tracker.tasks['02.01'].metadata['after'], ['G53.1'])
        self.assertEqual(self.waits(), {'r3': ['r1'], 'r2': ['r3']})
        self.assertEqual(self.cli('check', '--generated', '--strict-evidence')['result'], 'ok')


if __name__ == '__main__':
    unittest.main()
