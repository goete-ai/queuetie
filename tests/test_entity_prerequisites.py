"""Typed boundaries share native graph, publication and evidence semantics."""
from copy import deepcopy

from disposition_storage_support import managed, forbid_providers
from queuetie.acceptance import status as acceptance_status, validate_snapshot, fingerprint
from queuetie.errors import TaskError
from queuetie.journal import read_journal
from queuetie.milestone_ops import change_milestone
from queuetie.milestone_reorganization import reorganize_milestones
from queuetie.operations import add_task, edit_task, done_task, initialize
from queuetie.prerequisite_ops import change_prerequisites
from queuetie.references import inspect
from queuetie.release_ops import change_release
from queuetie.sequence_ops import change_sequence
from queuetie.tracker import Tracker
from queuetie.validation import check_project
from test_product import ProductCase


def request(*edits):
    return {'edits': list(edits)}


class EntityPrerequisiteTests(ProductCase):
    def world(self, *, paths=None):
        initialize(self.root, paths=paths)
        for ident in ('01.01', '02.01', '03.01', '04.01', '05.01', '06.01',
                      'G41.1', 'G42.1', 'G43.1', 'G44.1', 'G45.1', 'G46.1'):
            add_task(self.root, ident, title='Preserved ' + ident, aliases=['alias-' + ident])
        for name, items in (('a', ['03.01', 'G41.1']), ('b', ['04.01', 'G42.1'])):
            change_sequence(self.root, 'add', name, title=name, items=items)
        for name, member, gate in (('a', '05.01', 'G43.1'), ('b', '06.01', 'G44.1')):
            change_milestone(self.root, 'add', name, title=name, items=[member], gate=gate, convert_gate=True)
        for name, gate in (('a', 'G45.1'), ('b', 'G46.1')):
            change_release(self.root, 'add', name, title=name, gate=gate, commitments=[], convert_gate=True)
        return Tracker(self.root)

    def edit(self, dependent, requires, **kwargs):
        return change_prerequisites(self.root, request(dict(dependent=dependent, requires=requires)), **kwargs)

    def test_all_endpoint_pairs_in_both_directions_and_no_start_barrier(self):
        self.world()
        a = ['task:01.01:completion', 'sequence:a:acceptance', 'milestone:a:acceptance', 'release:a:acceptance']
        b = ['task:02.01:completion', 'sequence:b:acceptance', 'milestone:b:acceptance', 'release:b:acceptance']
        with forbid_providers():
            for left, right in ((a, b), (b, a)):
                for owner in left:
                    for target in right:
                        with self.subTest(owner=owner, target=target):
                            tracker, report = self.edit(owner, [target])
                            gate = report['edits'][0]['task']
                            endpoint = inspect(tracker, target)['targets'][0]
                            self.assertIn('typed requires ' + target, tracker.edges[gate][endpoint])
                            self.assertFalse(tracker.status(gate)['prerequisite_ready'])
                            for member in ('03.01', '04.01', '05.01', '06.01'):
                                self.assertTrue(tracker.status(member)['prerequisite_ready'])
                            self.edit(owner, [])

    def test_explicit_implementation_ungated_empty_and_external_blockers(self):
        self.world()
        edit_task(self.root, '03.01', changes={'requires': ['02.01']})
        change_sequence(self.root, 'add', 'ungated', title='No closure', items=['01.01'])
        change_sequence(self.root, 'add', 'empty', title='Empty', items=[])
        tracker, report = self.edit('release:b:acceptance', ['sequence:a:implementation', 'sequence:ungated:implementation', 'sequence:empty:implementation'], dry_run=True)
        rows = report['references']['G46.1']
        row = next(r for r in rows if r['identity'] == 'a')
        self.assertEqual(row['targets'], ['03.01'])
        self.assertEqual(row['closure'], ['02.01', '03.01'])
        self.assertNotIn('G41.1', row['closure'])
        self.assertEqual(next(r for r in rows if r['identity'] == 'empty')['targets'], [])
        self.assertEqual({b['task'] for b in row['blockers']}, {'02.01', '03.01'})
        saved = managed(self.root)
        for ref in ('sequence:ungated:acceptance', 'sequence:empty:acceptance', 'sequence:a', 'milestone:a:completion',
                    'sequence:missing:implementation', 'task:G41:completion', 'release:missing:acceptance'):
            with self.subTest(ref=ref), self.assertRaises(TaskError):
                self.edit('01.01', [ref])
        with self.assertRaisesRegex(TaskError, 'dependent'):
            self.edit('sequence:a:implementation', [])
        self.assertEqual(saved, managed(self.root))

    def test_aliases_namespaces_and_canonical_storage(self):
        self.world()
        edit_task(self.root, '01.01', changes={'aliases': ['a']})
        tracker, _ = self.edit('task:alias-02.01:completion', ['task:a:completion'])
        self.assertEqual(tracker.tasks['02.01'].metadata['requires'], ['task:01.01:completion'])
        edit_task(self.root, '01.01', changes={'aliases': []})
        edit_task(self.root, '05.01', changes={'aliases': ['a']})
        self.assertEqual(Tracker(self.root).expand('task:01.01:completion'), ['01.01'])
        self.assertEqual(inspect(Tracker(self.root), 'sequence:a:acceptance')['targets'], ['G41.1'])
        with self.assertRaisesRegex(TaskError, 'duplicate'):
            change_prerequisites(self.root, request(dict(dependent='milestone:a:acceptance', requires=[]),
                                                   dict(dependent='G43.1', after=[])))

    def test_cross_entity_cycle_and_atomic_final_graph_bulk(self):
        self.world()
        self.edit('milestone:a:acceptance', ['release:b:acceptance'])
        before = managed(self.root)
        with self.assertRaisesRegex(TaskError, 'cycle'):
            self.edit('release:b:acceptance', ['milestone:a:acceptance'])
        self.assertEqual(before, managed(self.root))
        raw = request(dict(dependent='release:b:acceptance', requires=['milestone:a:acceptance']),
                      dict(dependent='milestone:a:acceptance', requires=[]))
        _, preview = change_prerequisites(self.root, raw, dry_run=True)
        self.assertEqual(before, managed(self.root))
        tracker, report = change_prerequisites(self.root, raw, expected_revision=preview['revision'])
        self.assertEqual(tracker.edges['G46.1']['G43.1'], ['requires', 'typed requires milestone:a:acceptance'])
        self.assertNotIn('G46.1', tracker.edges['G43.1'])
        saved = managed(self.root)
        self.assertFalse(change_prerequisites(self.root, raw)[1]['changed'])
        self.assertEqual(saved, managed(self.root))
        check_project(tracker, generated=True, strict_evidence=True)

    def test_stale_membership_alias_config_and_dependency_capture(self):
        self.world()
        raw = request(dict(dependent='02.01', requires=['sequence:a:implementation']))
        _, preview = change_prerequisites(self.root, raw, dry_run=True)
        change_sequence(self.root, 'edit', 'a', items=['03.01', '01.01', 'G41.1'])
        saved = managed(self.root)
        with self.assertRaisesRegex(TaskError, 'preview again'):
            change_prerequisites(self.root, raw, expected_revision=preview['revision'])
        self.assertEqual(saved, managed(self.root))
        raw = request(dict(dependent='02.01', requires=['task:alias-01.01:completion']))
        _, preview = change_prerequisites(self.root, raw, dry_run=True)
        edit_task(self.root, '01.01', changes={'aliases': []})
        with self.assertRaisesRegex(TaskError, 'preview again'):
            change_prerequisites(self.root, raw, expected_revision=preview['revision'])

    def test_joint_units_inherit_blockers_and_durable_after_cannot_order_peers(self):
        self.world()
        add_task(self.root, '01.02', title='Joint peer')
        edit_task(self.root, '01.01', also=['01.02'], changes={'unit': 'pair'})
        tracker, _ = self.edit('01.01', ['milestone:a:acceptance'])
        self.assertEqual(tracker.blockers('unit:pair')[0]['task'], 'G43.1')
        tracker, _ = self.edit('01.01', ['task:01.02:completion'])
        self.assertEqual(tracker.edges['01.01']['01.02'], ['requires', 'typed requires task:01.02:completion'])
        with self.assertRaisesRegex(TaskError, 'durable ordering'):
            change_prerequisites(self.root, request(dict(dependent='01.01', after=['task:01.02:completion'])))

    def test_sequence_acceptance_frozen_evidence_and_completed_consumers(self):
        self.world()
        self.edit('release:b:acceptance', ['sequence:a:acceptance'])
        done_task(self.root, '03.01', message='Implementation tested')
        self.assertTrue(Tracker(self.root).status('G41.1')['prerequisite_ready'])
        with self.assertRaises(TaskError):
            done_task(self.root, 'G46.1', message='Not yet accepted')
        done_task(self.root, 'G41.1', message='Sequence explicitly accepted')
        done_task(self.root, 'G46.1', message='Release explicitly accepted')
        tracker = Tracker(self.root)
        journal = read_journal(tracker.config.done)
        snap = journal.by_task['G46.1'][-1].acceptance
        self.assertEqual(snap['schema'], 3)
        self.assertEqual(snap['scope']['references']['G46.1'][0]['targets'], ['G41.1'])
        self.assertTrue(acceptance_status(tracker, journal, 'G41.1')['accepted'])
        saved = managed(self.root)
        with self.assertRaises(TaskError):
            change_sequence(self.root, 'remove', 'a')
        with self.assertRaises(TaskError):
            change_sequence(self.root, 'edit', 'a', items=['03.01'])
        self.assertEqual(saved, managed(self.root))
        change_sequence(self.root, 'edit', 'a', title='Renamed display title')
        self.assertEqual(snap, read_journal(tracker.config.done).by_task['G46.1'][-1].acceptance)
        self.assertTrue(acceptance_status(Tracker(self.root), read_journal(tracker.config.done), 'G46.1')['accepted'])
        broken = deepcopy(snap)
        broken['scope']['references']['G46.1'][0]['targets'] = []
        broken['scope_revision'] = fingerprint(broken['scope'])
        broken['revision'] = fingerprint({k: broken[k] for k in ('scope_revision', 'evidence', 'gate_history')})
        with self.assertRaisesRegex(TaskError, 'expansion'):
            validate_snapshot(broken)
        check_project(Tracker(self.root), generated=True, strict_evidence=True)

    def test_empty_sequence_reference_completed_consumer_requires_correction(self):
        self.world()
        change_sequence(self.root, 'add', 'empty', title='Empty', items=[])
        self.edit('01.01', ['sequence:empty:implementation'])
        done_task(self.root, '01.01', message='Empty implementation expansion reviewed')
        done_task(self.root, '02.01', message='Already complete new member')
        saved = managed(self.root)
        with self.assertRaisesRegex(TaskError, 'completed'):
            change_sequence(self.root, 'edit', 'empty', items=['02.01'])
        self.assertEqual(saved, managed(self.root))

    def test_existing_native_authoring_and_delivery_composition_keep_typed_intent(self):
        self.world()
        edit_task(self.root, '02.01', changes={'requires': ['task:alias-01.01:completion']})
        change_milestone(self.root, 'edit', 'b', requires=['sequence:a:implementation'])
        change_release(self.root, 'edit', 'a', requires=['milestone:a:acceptance'])
        raw = dict(targets=[], source={}, destination=None, position=None, reason='Typed final graph',
                   delivery=dict(gates={'G46.1': {'requires': ['milestone:a:acceptance']}}), request_id='typed:1')
        _, report = reorganize_milestones(self.root, raw, dry_run=True)
        raw['actions'] = report['required_actions']
        tracker, report = reorganize_milestones(self.root, raw)
        self.assertEqual(tracker.tasks['G46.1'].metadata['requires'], ['milestone:a:acceptance'])
        self.assertTrue(reorganize_milestones(self.root, raw)[1]['already_applied'])
        check_project(tracker, generated=True, strict_evidence=True)

    def test_bulk_new_milestone_reference_resolves_only_in_final_graph(self):
        self.world()
        add_task(self.root, 'G47.1', title='New empty boundary')
        raw = dict(targets=[], source={}, destination=None, position=None, reason='Final bindings',
                   delivery=dict(milestones={'new': dict(title='New', items=[], gate='G47.1')},
                                 convert_gates=['G47.1'],
                                 gates={'release:b:acceptance': {'requires': ['milestone:new:acceptance']}}))
        _, preview = reorganize_milestones(self.root, raw, dry_run=True)
        raw['actions'] = preview['required_actions']
        tracker, _ = reorganize_milestones(self.root, raw)
        self.assertIn('G47.1', tracker.edges['G46.1'])
        check_project(tracker, generated=True, strict_evidence=True)

    def test_model_authoring_rejects_changed_typed_scope_before_publication(self):
        self.world()
        from queuetie.model_publication import ModelPublicationRevision
        tracker = Tracker(self.root)
        revision = ModelPublicationRevision.capture(tracker, operation='edit', targets=['02.01'],
            fields=['requires'], references=['sequence:a:implementation'])
        change_sequence(self.root, 'edit', 'a', items=['03.01', '01.01', 'G41.1'])
        with self.assertRaisesRegex(TaskError, 'reference changed'):
            revision.validate(Tracker(self.root), operation='edit', targets=['02.01'])

    def test_transfer_of_completed_member_reopens_typed_consumer_even_when_edges_were_empty(self):
        self.world()
        change_sequence(self.root, 'add', 'empty', title='Empty', items=[])
        self.edit('01.01', ['sequence:empty:implementation'])
        done_task(self.root, '02.01', message='Member verified')
        done_task(self.root, '01.01', message='Consumer verified')
        from queuetie.moves import move_tasks
        raw = dict(targets=['02.01'], source={'02.01': None}, destination='empty', position=0,
                   reason='Review new implementation prerequisite')
        _, preview = move_tasks(self.root, raw, dry_run=True)
        self.assertIn('01.01', preview['required_actions']['reopen'])
        raw['actions'] = preview['required_actions']
        tracker, _ = move_tasks(self.root, raw)
        self.assertNotIn('01.01', tracker.done)
        self.assertIn('02.01', tracker.done)
        check_project(tracker, generated=True, strict_evidence=True)

    def test_retargeted_milestone_binding_exposes_completed_consumers(self):
        self.world()
        self.edit('01.01', ['milestone:a:acceptance'])
        for ident in ('05.01', '06.01', 'G43.1', 'G44.1', '01.01'):
            done_task(self.root, ident, message='Verified ' + ident)
        raw = dict(targets=[], source={}, destination=None, position=None, reason='Explicit retarget review',
                   delivery=dict(milestones={'a': dict(gate='G44.1'), 'b': dict(gate='G43.1')}))
        saved = managed(self.root)
        _, preview = reorganize_milestones(self.root, raw, dry_run=True)
        self.assertIn('01.01', preview['required_actions']['reopen'])
        self.assertEqual(preview['reference_changes']['01.01']['before'][0]['targets'], ['G43.1'])
        self.assertEqual(preview['reference_changes']['01.01']['after'][0]['targets'], ['G44.1'])
        self.assertFalse(preview['can_apply'])
        self.assertEqual(saved, managed(self.root))

    def test_multiple_reasons_deduplicate_endpoints_and_freeze_exact_provenance(self):
        self.world()
        tracker, _ = self.edit('release:b:acceptance', ['G43.1', 'milestone:a:acceptance', 'task:G43.1:completion'])
        self.assertEqual(tracker.edges['G46.1']['G43.1'], ['requires', 'typed requires milestone:a:acceptance',
                                                       'typed requires task:G43.1:completion'])
        for ident in ('05.01', 'G43.1', 'G46.1'):
            done_task(self.root, ident, message='Verified ' + ident)
        check_project(Tracker(self.root), generated=True, strict_evidence=True)

    def test_stale_current_scope_cannot_turn_unknown_history_into_acceptance(self):
        self.world()
        done_task(self.root, '03.01', message='Implementation')
        done_task(self.root, 'G41.1', no_message=True)
        saved = managed(self.root)
        with self.assertRaisesRegex(TaskError, 'completed'):
            self.edit('01.01', ['sequence:a:acceptance'])
        self.assertEqual(saved, managed(self.root))
        # A legacy task-completion reference still has its original meaning.
        tracker, _ = self.edit('01.01', ['task:G41.1:completion'])
        self.assertTrue(tracker.status('01.01')['prerequisite_ready'])
        done_task(self.root, '01.01', message='Completion boundary reviewed')
        check_project(Tracker(self.root), generated=True, strict_evidence=True)

    def test_transitive_prerequisite_change_of_completed_consumer_requires_reopen(self):
        self.world()
        self.edit('01.01', ['sequence:b:implementation'])
        for ident in ('02.01', '04.01', '01.01'):
            done_task(self.root, ident, message='Verified ' + ident)
        saved = managed(self.root)
        with self.assertRaisesRegex(TaskError, 'completed'):
            edit_task(self.root, '04.01', changes={'requires': ['02.01']})
        self.assertEqual(saved, managed(self.root))

    def test_off_plan_typed_references_remain_dormant_and_do_not_adopt_acceptance(self):
        self.world()
        done_task(self.root, '03.01', message='Implementation')
        done_task(self.root, 'G41.1', no_message=True)
        for ident, disposition in (('08.01', 'unplanned'), ('08.02', 'rejected')):
            add_task(self.root, ident, title='Dormant idea', disposition=disposition,
                     reason='Not committed' if disposition == 'rejected' else None,
                     requires=['sequence:a:acceptance'])
        tracker = Tracker(self.root)
        self.assertEqual(tracker.edges['08.01'], {})
        self.assertEqual(tracker.edges['08.02'], {})
        self.assertNotIn('G41.1', tracker.acceptance_gates)
        self.assertFalse(tracker.status('08.01')['selectable'])
        check_project(tracker, generated=True, strict_evidence=True)
