"""40.01: the roadmap contract's examples, checked against today's reports.

docs/ROADMAP-VIEWS.md is a design contract; 40.02 implements the renderer.
These tests build contract examples 1-4 through the current API and check that
the existing milestone, release, delivery and dependency reports already supply
every fact the roadmap will render. They do not test a roadmap renderer.
"""
from queuetie.delivery_reports import frontier_paths
from queuetie.errors import TaskError
from queuetie.impact import effective_dependencies
from queuetie.lifecycle import reopen_task
from queuetie.milestone_ops import change_milestone
from queuetie.operations import add_task, done_task, initialize
from queuetie.release_ops import change_release
from queuetie.sequence_ops import change_sequence
from queuetie.tracker import Tracker
from test_product import ProductCase


class RoadmapContractExamples(ProductCase):
    def example_one(self):
        """Release v1 commits to parser {01.01, 01.02} and adapter {02.01}."""
        initialize(self.root)
        for ident in ('01.01', '01.02', '02.01', 'G42.1', 'G43.1', 'G50.1'):
            add_task(self.root, ident, title='Work ' + ident)
        change_milestone(self.root, 'add', 'parser', title='Parser', items=['01.01', '01.02'],
                         gate='G42.1', convert_gate=True)
        change_milestone(self.root, 'add', 'adapter', title='Adapter', items=['02.01'], gate='G43.1', convert_gate=True)
        change_release(self.root, 'add', 'v1', title='Version one', gate='G50.1', convert_gate=True,
                       commitments=[{'milestone': 'parser'}, {'milestone': 'adapter'}], requires=['G42.1', 'G43.1'])
        done_task(self.root, '01.01', message='Parser part one verified.')
        return Tracker(self.root)

    def test_release_with_several_milestones(self):
        tracker = self.example_one()
        release = tracker.release_status('v1')
        resolved = {r['milestone']: (r['required_gate'], r['covered']) for r in release['coverage']['commitments']}
        self.assertEqual(resolved, {'parser': ('G42.1', True), 'adapter': ('G43.1', True)})
        self.assertEqual(release['acceptance']['state'], 'pending')
        parser, adapter = tracker.milestone_status('parser'), tracker.milestone_status('adapter')
        self.assertEqual((parser['done'], parser['total'], parser['acceptance']['state']), (1, 2, 'pending'))
        self.assertEqual((adapter['done'], adapter['total']), (0, 1))
        # Listing parser before adapter adds no edge between them.
        for gate, other in (('G42.1', 'G43.1'), ('G43.1', 'G42.1')):
            self.assertNotIn(other, {e['prerequisite'] for e in effective_dependencies(tracker, gate)})

    def test_overlapping_unowned_unplanned_and_rejected_work(self):
        self.example_one()
        # Only completed, historical membership may overlap: a pending
        # commitment has exactly one primary owner.
        add_task(self.root, '03.01', title='Shared work')
        change_milestone(self.root, 'edit', 'adapter', items=['02.01', '03.01'])
        with self.assertRaisesRegex(TaskError, 'duplicate pending milestone ownership'):
            change_milestone(self.root, 'edit', 'parser', items=['01.01', '01.02', '03.01'])
        done_task(self.root, '03.01', message='Shared work verified.')
        change_milestone(self.root, 'edit', 'parser', items=['01.01', '01.02', '03.01'])
        add_task(self.root, '04.01', title='Unowned planned work')
        add_task(self.root, '05.01', title='Idea', disposition='unplanned', reason='Review later')
        add_task(self.root, '05.02', title='Declined', disposition='rejected', reason='Out of scope')
        tracker = Tracker(self.root)
        self.assertEqual(sorted(tracker.status('03.01')['delivery_membership']['milestones']), ['adapter', 'parser'])
        # Counted in each milestone's own scope ...
        self.assertIn('03.01', tracker.milestone_status('parser')['items'])
        self.assertIn('03.01', tracker.milestone_status('adapter')['items'])
        # ... but once in the release's implementation identities.
        release = tracker.release_status('v1', limit=None)
        self.assertEqual(release['items'], ['01.01', '01.02', '02.01', '03.01'])
        self.assertEqual(release['total'], 4)
        delivery = tracker.delivery_status(limit=None)
        self.assertEqual(delivery['ownership']['unowned'], ['04.01'])
        self.assertEqual([r['task'] for r in delivery['inventory']['unplanned']], ['05.01'])
        self.assertEqual([r['task'] for r in delivery['inventory']['rejected']], ['05.02'])
        self.assertFalse({'05.01', '05.02'} & {r['task'] for r in delivery['members']})

    def test_sequence_crossing_milestones_shows_only_real_order(self):
        self.example_one()
        change_sequence(self.root, 'add', 'flow', title='Flow', items=['01.02', '02.01'])
        tracker = Tracker(self.root)
        edges = {e['prerequisite']: e['kinds'] for e in effective_dependencies(tracker, '02.01')}
        self.assertEqual(edges, {'01.02': ['sequence flow']})
        # The member's nearest unfinished prerequisite carries the provenance shown in its row.
        nearest = frontier_paths(tracker, '02.01')
        self.assertEqual(list(nearest), ['01.02'])
        self.assertEqual(nearest['01.02'][0]['kinds'], ['sequence flow'])
        self.assertEqual(tracker.status('02.01')['delivery_membership']['milestones'], ['adapter'])
        self.assertEqual(tracker.status('01.02')['delivery_membership']['milestones'], ['parser'])
        self.assertFalse({'01.01', '01.02'} & {e['prerequisite'] for e in effective_dependencies(tracker, '02.01')
                                               if 'sequence flow' not in e['kinds']})

    def test_accepted_milestone_whose_scope_later_changed(self):
        self.example_one()
        done_task(self.root, '02.01', message='Adapter verified.')
        done_task(self.root, 'G43.1', message='Adapter accepted.')
        self.assertEqual(Tracker(self.root).milestone_status('adapter')['acceptance']['state'], 'accepted')
        add_task(self.root, '02.02', title='Late adapter work')
        with self.assertRaises(TaskError):  # changing accepted scope needs an explicit reopen first
            change_milestone(self.root, 'edit', 'adapter', items=['02.01', '02.02'])
        reopen_task(self.root, 'G43.1', reason='Adapter scope grows')
        change_milestone(self.root, 'edit', 'adapter', items=['02.01', '02.02'])
        adapter = Tracker(self.root).milestone_status('adapter')
        self.assertEqual((adapter['done'], adapter['total'], adapter['acceptance']['state']), (1, 2, 'pending'))
        last = adapter['acceptance_history'][-1]['snapshot']['scope']['members']
        self.assertEqual(last, ['02.01'])
        self.assertEqual(sorted(set(adapter['items']) - set(last)), ['02.02'])  # added since acceptance
