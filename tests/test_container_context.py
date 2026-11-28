"""49.01: container descriptions are shown with their member tasks.

Milestone `web` and release `r1` (which commits `web`) carry obligation text,
and sequence `steps` holds 01.01 and 02.01. Milestone `bare` has no
description and contributes nothing. 03.01 belongs to no container.
"""
import json
from pathlib import Path

from queuetie.api import Project
from queuetie.milestone_ops import change_milestone
from queuetie.operations import add_task, done_task, initialize
from queuetie.release_ops import change_release
from queuetie.sequence_ops import change_sequence
from queuetie.tracker import Tracker
from test_product import ProductCase

WEB = '## Web delivery obligations\n\nShip to the CDN and pass the accessibility audit.'
R1 = 'Client coverage: test on the three supported clients.'
STEPS = 'Work through the steps in order.'


def world(root):
    initialize(root)
    add_task(root, '01.01', title='Build page', description='Page specifics.')
    for ident, title in (('01.02', 'Wire API'), ('01.03', 'Polish'), ('02.01', 'Document'), ('03.01', 'Loner'),
                         ('G41.1', 'Accept web'), ('G42.1', 'Accept bare'), ('G51.1', 'Accept r1')):
        add_task(root, ident, title=title)
    change_milestone(root, 'add', 'web', title='Web', description=WEB, items=['01.01', '01.02'],
                     gate='G41.1', convert_gate=True)
    change_milestone(root, 'add', 'bare', title='Bare', items=['01.03'], gate='G42.1', convert_gate=True)
    change_release(root, 'add', 'r1', title='Release one', description=R1, gate='G51.1', convert_gate=True,
                   commitments=[{'milestone': 'web'}], requires=['G41.1'])
    change_sequence(root, 'add', 'steps', title='Steps', description=STEPS, items=['01.01', '02.01'])


def sources(rows):
    return [(row['kind'], row['name']) for row in rows]


class ContainerContextTests(ProductCase):
    def setUp(self):
        super().setUp()
        world(self.root)

    def data(self, *args):
        return json.loads(self.cli('--json', *args).stdout)['data']

    def test_members_show_each_container_description_in_every_addressed_report(self):
        expected = [dict(kind='sequence', name='steps', title='Steps', description=STEPS),
                    dict(kind='milestone', name='web', title='Web', description=WEB),
                    dict(kind='release', name='r1', title='Release one', description=R1)]
        status = self.data('status', '01.01')
        self.assertEqual(status['inherited_context'], expected)
        self.assertEqual(status['description'], 'Page specifics.')  # the task's own text is untouched
        self.assertEqual(self.data('status', '01.01', '--context')['inherited_context'], expected)
        read = self.data('read', '--method', 'status', '--args', '["01.01"]')
        self.assertEqual(read['report']['inherited_context'], expected)
        self.assertEqual(Project(Path(self.root).resolve()).capture().status('01.01').data['inherited_context'], expected)
        # Release membership follows its committed milestone; the empty `bare`
        # description and closing gates contribute nothing.
        self.assertEqual(sources(self.data('status', '01.02')['inherited_context']), [('milestone', 'web'), ('release', 'r1')])
        self.assertEqual(sources(self.data('status', '02.01')['inherited_context']), [('sequence', 'steps')])
        for ident in ('01.03', '03.01', 'G41.1', 'G51.1'):
            with self.subTest(ident=ident):
                self.assertNotIn('inherited_context', self.data('status', ident))
        # Only the new field differs; every existing field keeps its shape.
        self.assertEqual(set(status) - {'inherited_context'}, set(self.data('status', '03.01')))
        # Paginated inventory rows stay compact.
        self.assertTrue(all('inherited_context' not in row for row in self.data('status', '--all')['items']))
        text = self.cli('status', '01.01').stdout
        self.assertIn('Inherited from milestone web — Web:\n' + WEB, text)
        self.assertLess(text.index('Inherited from sequence steps'), text.index('Inherited from milestone web'))
        self.assertIn('Inherited from release r1 — Release one:\n' + R1, self.cli('status', '01.01', '--context').stdout)
        self.assertNotIn('Inherited from', self.cli('status', '03.01').stdout)

    def test_editing_a_container_description_changes_members_without_writing_them(self):
        before = Tracker(self.root)
        blocks = {i: before.tasks[i].body for i in ('01.01', '01.02')}
        change_milestone(self.root, 'edit', 'web', description='Ship to the CDN only.')
        after = Tracker(self.root)
        self.assertEqual({i: after.tasks[i].body for i in blocks}, blocks)
        for ident in blocks:
            rows = {row['name']: row['description'] for row in after.status(ident)['inherited_context']}
            self.assertEqual(rows['web'], 'Ship to the CDN only.')
        self.cli('check', '--generated', '--strict-evidence')

    def test_accepted_milestone_description_change_is_stale_and_members_stay_complete(self):
        for ident, message in (('01.01', 'Built.'), ('01.02', 'Wired.'), ('G41.1', 'Accepted web.')):
            done_task(self.root, ident, message=message)
        self.assertEqual(Tracker(self.root).milestone_status('web')['acceptance']['state'], 'accepted')
        # A native edit is refused until the accepted gate is reopened, as before.
        refusal = self.cli('edit', 'web', '--milestone', '--description', 'Changed.', expected=2)
        self.assertIn('reopen the completed scoped gate', refusal.stderr)
        tasks = self.root / 'TASKS.md'
        tasks.write_text(tasks.read_text().replace('pass the accessibility audit.', 'skip the audit.'))
        tracker = Tracker(self.root)
        self.assertEqual(tracker.milestone_status('web')['acceptance']['state'], 'stale')
        member = tracker.status('01.01')
        self.assertTrue(member['complete'])
        self.assertIn('skip the audit.', {row['name']: row['description'] for row in member['inherited_context']}['web'])

    def test_roadmap_shows_each_container_description_once(self):
        report = self.data('status', '--roadmap')
        release, = report['releases']
        self.assertEqual((release['description'], release['milestones'][0]['description']), (R1, WEB))
        self.assertEqual(report['unreleased_milestones'][0]['description'], '')
        text = self.cli('status', '--roadmap').stdout
        self.assertEqual((text.count(R1), text.count('Ship to the CDN')), (1, 1))
        self.assertLess(text.index('## Release r1'), text.index(R1))
        self.assertLess(text.index('### Milestone web'), text.index('Ship to the CDN'))
