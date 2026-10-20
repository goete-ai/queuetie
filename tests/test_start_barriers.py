"""37.01 container start barriers: stored once, inherited by every member."""
from disposition_storage_support import managed, forbid_providers
from queuetie.api import Project
from queuetie.errors import TaskError
from queuetie.journal import read_journal
from queuetie.milestone_ops import change_milestone
from queuetie.milestone_reorganization import reorganize_milestones
from queuetie.moves import move_tasks
from queuetie.operations import add_task, done_task, edit_task, initialize
from queuetie.prerequisite_ops import change_prerequisites
from queuetie.references import inspect
from queuetie.release_ops import change_release
from queuetie.sequence_ops import change_sequence
from queuetie.tracker import Tracker
from queuetie.validation import check_project
from test_product import ProductCase

R1 = 'milestone:r1:acceptance'


def request(*edits):
    return {'edits': list(edits)}


def bulk(*operations, key='barrier:bulk'):
    return dict(schema_version=1, request_id=key, operations=list(operations))


class StartBarrierTests(ProductCase):
    def world(self):
        initialize(self.root)
        for ident in ('01.01', '02.01', '02.02', '02.03', '03.01', '03.02', '05.01', '05.02',
                      '06.01', '06.02', '07.01', '07.02', '07.03', 'G41.1', 'G42.1', 'G43.1', 'G44.1'):
            add_task(self.root, ident, title='Work ' + ident)
        change_milestone(self.root, 'add', 'r1', title='Release one work', items=['01.01'], gate='G41.1', convert_gate=True)
        change_milestone(self.root, 'add', 'r2', title='Release two work', items=['02.01'], gate='G42.1', convert_gate=True)
        change_sequence(self.root, 'add', 's', title='Ordered', items=['03.01', '03.02', 'G43.1'])
        change_sequence(self.root, 'add', 'u', title='Ungated', items=['07.01', '07.02', '07.03'])
        change_release(self.root, 'add', 'v2', title='Version two', gate='G44.1',
                       commitments=[{'milestone': 'r2'}], convert_gate=True)
        return Tracker(self.root)

    def barrier(self, dependent, requires=None, after=None, **kwargs):
        row = dict(dependent=dependent)
        if requires is not None:
            row['requires'] = requires
        if after is not None:
            row['after'] = after
        return change_prerequisites(self.root, request(row), **kwargs)

    def assertBarrier(self, tracker, member, target, provenance, relation='requires'):
        self.assertIn(relation, tracker.edges[member][target])
        self.assertIn(provenance, tracker.edges[member][target])
        self.assertFalse(tracker.status(member)['prerequisite_ready'])

    def test_each_container_kind_stores_once_and_blocks_every_member(self):
        self.world()
        cases = (('milestone:r2:start', ['02.01'], 'G42.1', 'start barrier of milestone r2'),
                 ('sequence:s:start', ['03.01', '03.02'], 'G43.1', 'start barrier of sequence s'),
                 ('release:v2:start', ['02.01'], 'G44.1', 'start barrier of release v2'))
        with forbid_providers():
            for dependent, members, gate, provenance in cases:
                with self.subTest(dependent=dependent):
                    original = (self.root / 'TASKS.md').read_bytes()
                    definitions = {i: t.body for i, t in Tracker(self.root).tasks.items()}
                    tracker, report = self.barrier(dependent, [R1])
                    self.assertEqual(report['edits'], [dict(dependent=dependent, task=None, members=members, requires=[R1])])
                    self.assertEqual(report['start_barriers'], {dependent: dict(before=None, after={'requires': [R1]})})
                    self.assertEqual(sorted(report['barrier_changes']), members)
                    text = (self.root / 'TASKS.md').read_text()
                    self.assertEqual(text.count('"start"'), 1)
                    # Stored once: no member definition is edited.
                    self.assertEqual(definitions, {i: t.body for i, t in tracker.tasks.items()})
                    for member in members:
                        self.assertBarrier(tracker, member, 'G41.1', provenance)
                    # The closing gate is reached through members, not given an edge.
                    self.assertNotIn('G41.1', tracker.edges[gate])
                    row = inspect(tracker, dependent)
                    self.assertEqual((row['members'], row['blocked_members'], row['start']), (members, members, {'requires': [R1]}))
                    self.assertEqual(row['barriers'][0]['targets'], ['G41.1'])
                    self.assertEqual(tracker.status(members[0], dependencies=True)['start_barriers'][0]['provenance'], provenance)
                    check_project(tracker, generated=True, strict_evidence=True)
                    tracker, report = self.barrier(dependent, [])
                    self.assertEqual(original, (self.root / 'TASKS.md').read_bytes())
                    self.assertTrue(all(tracker.status(m)['prerequisite_ready'] for m in members if m != '03.02'))

    def test_container_add_and_edit_fields_preserve_barriers_across_membership_edits(self):
        self.world()
        tracker, report = change_milestone(self.root, 'edit', 'r2', start_requires=[R1], start_after=['05.01'], dry_run=True)
        self.assertEqual(report['start_barriers']['milestone:r2:start']['after'], {'requires': [R1], 'after': ['05.01']})
        tracker, _ = change_milestone(self.root, 'edit', 'r2', start_requires=[R1], start_after=['05.01'],
                                      expected_revision=report['revision'])
        self.assertBarrier(tracker, '02.01', '05.01', 'start barrier of milestone r2', 'after')
        tracker, _ = change_milestone(self.root, 'edit', 'r2', title='Renamed')
        self.assertEqual(tracker.milestones['r2'].start_barrier, {'requires': [R1], 'after': ['05.01']})
        change_sequence(self.root, 'add', 'w', title='New with barrier', items=['06.01'], start_requires=['task:05.02:completion'])
        tracker, _ = change_sequence(self.root, 'edit', 'w', items=['06.01', '06.02'])
        self.assertEqual(tracker.sequences['w'].start_barrier, {'requires': ['task:05.02:completion']})
        self.assertBarrier(tracker, '06.02', '05.02', 'start barrier of sequence w')
        tracker, _ = change_release(self.root, 'edit', 'v2', start_after=['05.02'])
        self.assertBarrier(tracker, '02.01', '05.02', 'start barrier of release v2', 'after')
        tracker, _ = change_release(self.root, 'edit', 'v2', commitments=[{'milestone': 'r2'}], title='Retitled')
        self.assertEqual(tracker.releases['v2'].start_barrier, {'after': ['05.02']})
        tracker, _ = change_release(self.root, 'edit', 'v2', start_after=[])
        self.assertEqual(tracker.releases['v2'].start_barrier, {})
        self.assertNotIn('05.02', tracker.edges['02.01'])
        with self.assertRaises(TaskError):
            change_sequence(self.root, 'remove', 'w', start_requires=[])
        check_project(tracker, generated=True, strict_evidence=True)

    def test_members_added_later_inherit_through_every_authoring_path(self):
        self.world()
        self.barrier('milestone:r2:start', ['task:05.01:completion'])
        self.barrier('sequence:u:start', ['task:05.02:completion'])
        provenance = 'start barrier of milestone r2'
        # add --in-milestone
        updated = add_task(self.root, '02.04', title='Later member', in_milestone='r2', dry_run=True)
        self.assertEqual([r['provenance'] for r in updated.preview['barrier_changes']['02.04']['after']], [provenance])
        tracker = add_task(self.root, '02.04', title='Later member', in_milestone='r2')
        self.assertBarrier(tracker, '02.04', '05.01', provenance)
        # milestone edit
        _, preview = change_milestone(self.root, 'edit', 'r2', items=['02.01', '02.04', '02.02'], dry_run=True)
        self.assertEqual(list(preview['barrier_changes']), ['02.02'])
        tracker, _ = change_milestone(self.root, 'edit', 'r2', items=['02.01', '02.04', '02.02'])
        self.assertBarrier(tracker, '02.02', '05.01', provenance)
        # add --in-sequence and sequence edit
        tracker = add_task(self.root, '07.04', title='Appended', in_sequence='u')
        self.assertBarrier(tracker, '07.04', '05.02', 'start barrier of sequence u')
        # move
        raw = dict(targets=['06.01'], source={'06.01': None}, destination='u', position=0, reason='Join ordered work')
        _, preview = move_tasks(self.root, raw, dry_run=True)
        self.assertIn('06.01', preview['barrier_changes'])
        raw['actions'] = preview['required_actions']
        tracker, _ = move_tasks(self.root, raw, expected_revision=preview['revision'])
        self.assertBarrier(tracker, '06.01', '05.02', 'start barrier of sequence u')
        # bulk
        project = Project(self.root)
        raw = bulk(dict(kind='sequence', operation='edit', id='u', fields=dict(items=['06.01', '07.01', '07.02', '07.03', '07.04', '06.02'])))
        preview = project.preview(raw)
        self.assertEqual(list(preview.data['barrier_changes']), ['06.02'])
        project.apply(raw, expected_revision=preview.revision)
        self.assertBarrier(Tracker(self.root), '06.02', '05.02', 'start barrier of sequence u')
        # milestone reorganization
        raw = dict(targets=[], source={}, destination=None, position=None, reason='Adopt into r2',
                   delivery=dict(milestones={'r2': dict(items=['02.01', '02.02', '02.03', '02.04'])}))
        _, preview = reorganize_milestones(self.root, raw, dry_run=True)
        self.assertIn('02.03', preview['barrier_changes'])
        raw['actions'] = preview['required_actions']
        _, preview = reorganize_milestones(self.root, raw, dry_run=True)
        tracker, _ = reorganize_milestones(self.root, raw, expected_revision=preview['revision'])
        self.assertBarrier(tracker, '02.03', '05.01', provenance)
        self.assertEqual(tracker.milestones['r2'].start_barrier, {'requires': ['task:05.01:completion']})
        # Removing a member drops exactly its inherited barriers.
        tracker, report = change_sequence(self.root, 'edit', 'u', items=['06.01', '07.01', '07.02', '07.03', '07.04'], dry_run=True)
        self.assertEqual(report['barrier_changes']['06.02']['after'], [])
        tracker, _ = change_sequence(self.root, 'edit', 'u', items=['06.01', '07.01', '07.02', '07.03', '07.04'])
        self.assertTrue(tracker.status('06.02')['prerequisite_ready'])
        check_project(tracker, generated=True, strict_evidence=True)

    def test_sequence_barrier_survives_first_item_completion_reorder_and_removal(self):
        self.world()
        done_task(self.root, '03.01', message='Finished before the barrier')
        tracker, report = self.barrier('sequence:s:start', ['task:05.01:completion'])
        self.assertBarrier(tracker, '03.02', '05.01', 'start barrier of sequence s')
        self.assertIn('03.01', tracker.done)
        tracker, _ = self.barrier('sequence:u:start', after=['05.02'])
        change_sequence(self.root, 'edit', 'u', items=['07.02', '07.01', '07.03'])
        tracker = Tracker(self.root)
        self.assertEqual([r['task'] for r in tracker.blockers('07.02')], ['05.02'])
        for member in ('07.01', '07.02', '07.03'):
            self.assertIn('05.02', tracker.edges[member])
        tracker, _ = change_sequence(self.root, 'edit', 'u', items=['07.01', '07.03'])
        self.assertNotIn('05.02', tracker.edges['07.02'])
        self.assertIn('05.02', tracker.edges['07.01'])
        self.assertFalse(tracker.status('07.01')['prerequisite_ready'])
        check_project(tracker, generated=True, strict_evidence=True)

    def test_removing_barrier_unblocks_every_member_at_once(self):
        self.world()
        change_milestone(self.root, 'edit', 'r2', items=['02.01', '02.02', '02.03'])
        self.barrier('milestone:r2:start', ['task:05.01:completion'])
        tracker = Tracker(self.root)
        self.assertEqual([tracker.status(i)['prerequisite_ready'] for i in ('02.01', '02.02', '02.03')], [False] * 3)
        ready = {row['unit'] for row in tracker.ready_units()}
        tracker, report = self.barrier('milestone:r2:start', [])
        self.assertEqual(report['start_barriers'], {'milestone:r2:start': dict(before={'requires': ['task:05.01:completion']}, after=None)})
        self.assertEqual({row['task'] for row in report['eligibility_changes']}, {'02.01', '02.02', '02.03'})
        self.assertEqual({row['unit'] for row in tracker.ready_units()} - ready, {'02.01', '02.02', '02.03'})
        self.assertNotIn('"start"', (self.root / 'TASKS.md').read_text())

    def test_overlapping_containers_take_the_union_and_joint_units_inherit_whole(self):
        self.world()
        edit_task(self.root, '02.02', also=['02.03'], changes={'unit': 'pair'})
        change_milestone(self.root, 'edit', 'r2', items=['02.01', '02.02', '02.03'])
        change_sequence(self.root, 'add', 'o', title='Overlap', items=['02.01'], start_after=['05.02'])
        self.barrier('milestone:r2:start', ['task:05.01:completion'])
        tracker, _ = self.barrier('release:v2:start', after=['task:06.01:completion'])
        self.assertEqual(tracker.edges['02.01']['05.01'], ['requires', 'start barrier of milestone r2'])
        self.assertEqual(tracker.edges['02.01']['05.02'], ['after', 'start barrier of sequence o'])
        self.assertEqual(tracker.edges['02.01']['06.01'], ['after', 'start barrier of release v2'])
        rows = tracker.status('02.01', dependencies=True)['start_barriers']
        self.assertEqual([r['dependent'] for r in rows], ['milestone:r2:start', 'release:v2:start', 'sequence:o:start'])
        for member in ('02.02', '02.03'):
            self.assertIn('05.01', tracker.edges[member])
        self.assertEqual({b['task'] for b in tracker.blockers('unit:pair')}, {'05.01', '06.01'})
        # A release task commitment naming one joint member brings the whole unit.
        change_release(self.root, 'edit', 'v2', commitments=[{'task': '02.02', 'milestone': 'r2'}])
        tracker = Tracker(self.root)
        self.assertEqual(inspect(tracker, 'release:v2:start')['members'], ['02.02', '02.03'])
        self.assertNotIn('06.01', tracker.edges['02.01'])
        check_project(tracker, generated=True, strict_evidence=True)

    def test_self_reference_cycle_and_prerequisite_misuse_refusals(self):
        self.world()
        saved = managed(self.root)
        for dependent, ref in (('milestone:r2:start', 'milestone:r2:acceptance'), ('milestone:r2:start', 'task:02.01:completion'),
                               ('milestone:r2:start', 'G42.1'), ('sequence:s:start', 'sequence:s:implementation'),
                               ('sequence:s:start', 'sequence:s:acceptance'), ('sequence:u:start', '07.02'),
                               ('release:v2:start', 'release:v2:acceptance'), ('release:v2:start', 'milestone:r2:acceptance'),
                               ('release:v2:start', '02.01')):
            with self.subTest(dependent=dependent, ref=ref), self.assertRaises(TaskError) as error:
                self.barrier(dependent, [ref])
            self.assertEqual(error.exception.details.get('reason'), 'barrier_self_reference')
        self.assertEqual(saved, managed(self.root))
        self.barrier('milestone:r2:start', [R1])
        with self.assertRaisesRegex(TaskError, 'cycle'):
            self.barrier('milestone:r1:start', ['milestone:r2:acceptance'])
        with self.assertRaisesRegex(TaskError, 'cycle'):
            self.barrier('milestone:r1:start', ['02.01'])
        # Adding a barrier target into the container is refused the same way.
        self.barrier('sequence:u:start', ['task:05.01:completion'])
        saved = managed(self.root)
        with self.assertRaises(TaskError) as error:
            change_sequence(self.root, 'edit', 'u', items=['07.01', '07.02', '07.03', '05.01'])
        self.assertEqual(error.exception.details.get('reason'), 'barrier_self_reference')
        for ref in ('milestone:r2:start', 'sequence:s:start', 'release:v2:start'):
            with self.subTest(ref=ref), self.assertRaises(TaskError) as error:
                edit_task(self.root, '05.02', changes={'requires': [ref]})
            self.assertIn('only as a dependent', str(error.exception))
        raw = dict(targets=[], source={}, destination=None, position=None, reason='Wrong boundary',
                   delivery=dict(gates={'milestone:r2:start': {'requires': []}}))
        with self.assertRaises(TaskError):
            reorganize_milestones(self.root, raw, dry_run=True)
        with self.assertRaises(TaskError):
            self.barrier('milestone:missing:start', [R1])
        self.assertEqual(saved, managed(self.root))

    def test_previews_bind_barriers_and_membership_so_stale_applies_are_refused(self):
        self.world()
        raw = request(dict(dependent='milestone:r2:start', requires=[R1]))
        _, preview = change_prerequisites(self.root, raw, dry_run=True)
        change_milestone(self.root, 'edit', 'r2', items=['02.01', '02.02'])
        saved = managed(self.root)
        with self.assertRaisesRegex(TaskError, 'preview again') as error:
            change_prerequisites(self.root, raw, expected_revision=preview['revision'])
        self.assertEqual(error.exception.details['reason'], 'stale_revision')
        self.assertEqual(saved, managed(self.root))
        _, preview = change_milestone(self.root, 'edit', 'r2', items=['02.01', '02.02', '02.03'], dry_run=True)
        self.assertNotIn('barrier_changes', preview)
        self.barrier('milestone:r2:start', [R1])
        saved = managed(self.root)
        with self.assertRaisesRegex(TaskError, 'preview again'):
            change_milestone(self.root, 'edit', 'r2', items=['02.01', '02.02', '02.03'], expected_revision=preview['revision'])
        self.assertEqual(saved, managed(self.root))
        _, preview = change_release(self.root, 'edit', 'v2', start_requires=['05.01'], dry_run=True)
        self.barrier('release:v2:start', ['05.02'])
        with self.assertRaisesRegex(TaskError, 'preview again'):
            change_release(self.root, 'edit', 'v2', start_requires=['05.01'], expected_revision=preview['revision'])

    def test_typed_acceptance_barrier_keeps_31_07_recorded_acceptance_meaning(self):
        self.world()
        tracker, _ = self.barrier('milestone:r2:start', [R1])
        self.assertIn('G41.1', tracker.acceptance_gates)
        # A dependent container still means its acceptance gate only.
        tracker, _ = self.barrier('milestone:r2:acceptance', ['task:05.01:completion'])
        self.assertEqual(tracker.edges['G42.1']['05.01'], ['requires', 'typed requires task:05.01:completion'])
        self.assertNotIn('05.01', tracker.edges['02.01'])
        with self.assertRaisesRegex(TaskError, 'unmet prerequisites'):
            done_task(self.root, '02.01', message='Too early')
        done_task(self.root, '01.01', message='Release one implementation')
        done_task(self.root, 'G41.1', message='Release one accepted')
        tracker = Tracker(self.root)
        self.assertTrue(tracker.status('02.01')['prerequisite_ready'])
        done_task(self.root, '02.01', message='Release two work after acceptance')
        done_task(self.root, '05.01', message='Gate prerequisite')
        # The frozen milestone snapshot retains barrier-derived edges and provenance.
        done_task(self.root, 'G42.1', message='Release two accepted')
        tracker = Tracker(self.root)
        snapshot = read_journal(tracker.config.done).by_task['G42.1'][-1].acceptance
        self.assertIn('start barrier of milestone r2', snapshot['scope']['edges']['02.01']['G41.1'])
        check_project(tracker, generated=True, strict_evidence=True)

    def test_unscoped_historical_completion_is_not_retroactively_accepted_by_a_barrier(self):
        self.world()
        for ident in ('03.01', '03.02'):
            done_task(self.root, ident, message='Implementation ' + ident)
        done_task(self.root, 'G43.1', no_message=True)
        saved = managed(self.root)
        with self.assertRaisesRegex(TaskError, 'completed'):
            self.barrier('milestone:r2:start', ['sequence:s:acceptance'])
        self.assertEqual(saved, managed(self.root))
        # A completion reference keeps its ordinary meaning.
        tracker, _ = self.barrier('milestone:r2:start', ['task:G43.1:completion'])
        self.assertTrue(tracker.status('02.01')['prerequisite_ready'])
        done_task(self.root, '02.01', message='Completion boundary reviewed')
        check_project(Tracker(self.root), generated=True, strict_evidence=True)
