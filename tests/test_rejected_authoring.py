"""27.01: explicit rejection decisions are never delivery or completion claims."""
from copy import deepcopy
from unittest import mock

from queuetie.commitments import disposition_tasks
from queuetie.errors import TaskError
from queuetie.notes import note_task
from queuetie.operations import add_task, change_state, done_task, edit_task, initialize
from queuetie.sequence_ops import change_sequence
from queuetie.tracker import Tracker
from disposition_storage_support import PAIR, forbid_providers, managed
from unplanned_commitment_support import CommitmentCase, invoke

EMPTY_MEMBERSHIP = {'group_gates': [], 'sequence': None}


class RejectedAuthoringTests(CommitmentCase):
    def reject(self, *words, **kwargs):
        return self.change('idea', '--to', 'rejected', *words, **kwargs)

    def assert_rejected(self, ident, reason):
        tracker = self.strict()
        detail = tracker.status(ident)
        detail['planning_history'] = tracker.status(ident, history=True)['planning_history']
        self.assertEqual(detail['disposition'], 'rejected')
        self.assertFalse(detail['complete'])
        self.assertFalse(detail['selectable'])
        self.assertEqual(detail['delivery_membership'], EMPTY_MEMBERSHIP)
        self.assertEqual(detail['planning_decision']['reason'], reason)
        self.assertFalse(detail['planning_decision']['completion_evidence'])
        self.assertNotIn(ident, tracker.sequence_membership)
        self.assertNotIn(ident, tracker.state['deferrals'])
        self.assertTrue(all(not e['completion_evidence'] for e in detail['planning_history']))
        return tracker, detail

    def test_planned_rejection_preserves_complete_record_and_progress_without_providers(self):
        note_task(self.root, 'idea', message='Investigation is not implementation.')
        before = Tracker(self.root)
        with forbid_providers():
            result = self.reject('--reason', '  Not implementing café\r\nKeep the evidence.  ')
            tracker, detail = self.assert_rejected('01.01', 'Not implementing café\r\nKeep the evidence.')
        self.assertEqual(result['changes'], {'01.01': {'before': 'planned', 'after': 'rejected', 'changed': True}})
        self.assertEqual(tracker.tasks['01.01'].description, before.tasks['01.01'].description)
        self.assertEqual(tracker.tasks['01.01'].metadata, {**before.tasks['01.01'].metadata, 'disposition': 'rejected'})
        self.assertEqual(detail['model_override'], PAIR)
        self.assertEqual(tracker.resolve_id('idea'), '01.01')
        self.assertEqual(tracker.state['notes'], before.state['notes'])
        self.assertEqual(tracker.file_bytes('done'), before.file_bytes('done'))
        self.assertNotIn('01.01', tracker.state['completions'])
        self.assertEqual(len(detail['planning_history']), 1)

    def test_unplanned_rejection_retains_capture_event_and_leaves_live_review(self):
        add_task(self.root, '02.007', title='Investigate later', disposition='unplanned',
                 reason='Capture for review', aliases=['reviewed'])
        before = Tracker(self.root)
        captured = deepcopy(before.state['planning_events'][0])
        with forbid_providers():
            result = self.change('reviewed', '--to', 'rejected', '--reason', 'Investigation found no need')
            tracker, detail = self.assert_rejected('02.007', 'Investigation found no need')
            review = self.call('status', '--review')
        self.assertEqual(result['changes']['02.007']['before'], 'unplanned')
        self.assertEqual(tracker.state['planning_events'][0], captured)
        self.assertEqual([e['reason'] for e in detail['planning_history']],
                         ['Capture for review', 'Investigation found no need'])
        self.assertEqual(review['matched'], 0)
        self.assertEqual(tracker.file_bytes('done'), before.file_bytes('done'))

    def test_selected_sequence_rejection_requires_exact_explicit_effects_and_revision(self):
        add_task(self.root, 'G01.1', title='Acceptance')
        change_sequence(self.root, 'add', 'delivery', title='Delivery', items=['01.01', 'G01.1'])
        change_state(self.root, 'select', ident='idea')
        before = managed(self.root)
        preview = self.reject('--reason', 'Not in delivery', '--dry-run')
        self.assertFalse(preview['can_apply'])
        self.assertEqual(preview['missing_actions'], dict(clear_selection=['01.01'], cancel_deferrals=[],
            detach=['01.01'], acknowledge_gates=['G01.1'], reopen=[]))
        self.assertEqual(managed(self.root), before)
        self.refused('idea', '--to', 'rejected', '--reason', 'Not in delivery', code='conflict')
        args = ['idea', '--to', 'rejected', '--reason', 'Not in delivery', '--clear-selection', 'idea',
                '--detach-from-sequence', 'idea', '--acknowledge-gate', 'G01.1', '--request-id', 'reject.delivery']
        reviewed = self.change(*args, '--dry-run')
        result = self.change(*args, '--expected-revision', reviewed['revision'])
        tracker, _ = self.assert_rejected('01.01', 'Not in delivery')
        self.assertIsNone(tracker.state['current'])
        self.assertEqual(tracker.sequences['delivery'].items, ('G01.1',))
        self.assertFalse(tracker.tasks['G01.1'].done)
        self.assertFalse(result['completion_evidence'])
        before = managed(self.root)
        repeated = self.change(*args, '--expected-revision', reviewed['revision'])
        self.assertTrue(repeated['already_applied'])
        self.assertEqual(repeated['operation_id'], result['operation_id'])
        self.assertEqual(managed(self.root), before)

    def test_active_deferral_is_cancelled_only_by_named_consent_not_relabelled(self):
        self.call('defer', 'idea', '--reason', 'Still a planned commitment')
        before = Tracker(self.root)
        self.refused('idea', '--to', 'rejected', '--reason', 'Will not implement', code='conflict')
        preview = self.reject('--reason', 'Will not implement', '--dry-run')
        self.assertEqual(preview['missing_actions']['cancel_deferrals'], ['01.01'])
        self.reject('--reason', 'Will not implement', '--cancel-deferral', 'idea')
        tracker, detail = self.assert_rejected('01.01', 'Will not implement')
        self.assertEqual(tracker.state['deferral_events'][:-1], before.state['deferral_events'])
        self.assertEqual(tracker.state['deferral_events'][-1]['operation'], 'undefer')
        self.assertFalse(detail['deferred'])
        self.assertEqual(tracker.file_bytes('done'), before.file_bytes('done'))

    def test_completed_cycle_and_closed_gate_require_named_reopen_and_keep_old_success(self):
        add_task(self.root, 'G01.1', title='Accepted scope')
        done_task(self.root, 'idea', message='Actual implementation previously passed.')
        done_task(self.root, 'G01.1', message='Actual previous acceptance passed.')
        before = Tracker(self.root)
        preview = self.reject('--reason', 'Withdraw this feature', '--dry-run')
        self.assertEqual(set(preview['missing_actions']['reopen']), {'01.01', 'G01.1'})
        self.assertEqual(preview['missing_actions']['acknowledge_gates'], ['G01.1'])
        self.refused('idea', '--to', 'rejected', '--reason', 'Withdraw this feature', '--reopen', 'idea')
        self.reject('--reason', 'Withdraw this feature', '--reopen', 'idea', 'G01.1', '--acknowledge-gate', 'G01.1')
        tracker, detail = self.assert_rejected('01.01', 'Withdraw this feature')
        self.assertFalse(tracker.tasks['G01.1'].done)
        self.assertEqual(tracker.state['completions'], before.state['completions'])
        self.assertEqual(tracker.file_bytes('done'), before.file_bytes('done'))
        self.assertEqual(detail['planning_decision']['cycle_context']['completion_count'], 1)
        self.assertEqual(len(tracker.state['lifecycle']), len(before.state.get('lifecycle', [])) + 1)

    def test_planned_dependents_require_complete_explicit_batch_and_keep_relationships(self):
        add_task(self.root, '02.01', title='Dependent', requires=['01.01'], aliases=['dependent'])
        self.refused('idea', '--to', 'rejected', '--reason', 'No implementation', code='unmet_prerequisites')
        before = Tracker(self.root)
        result = self.change('idea', '--also', 'dependent', '--to', 'rejected', '--reason', 'Reject both commitments')
        self.assertEqual(result['tasks'], ['01.01', '02.01'])
        tracker, _ = self.assert_rejected('02.01', 'Reject both commitments')
        self.assertEqual(tracker.tasks['02.01'].metadata['requires'], ['01.01'])
        self.assertEqual(tracker.edges['02.01'], {})
        self.assertEqual(tracker.file_bytes('done'), before.file_bytes('done'))
        self.assertIsNone(tracker.next_task()['task'])

    def test_joint_unit_cannot_be_partially_rejected_and_batch_remains_one_decision(self):
        edit_task(self.root, 'idea', changes={'unit': 'together'})
        add_task(self.root, '01.02', title='Joint work', unit='together', aliases=['companion'])
        self.refused('idea', '--to', 'rejected', '--reason', 'Partial unit is not authorized')
        self.change('idea', '--also', 'companion', '--to', 'rejected', '--reason', 'Reject the whole unit')
        tracker, _ = self.assert_rejected('01.01', 'Reject the whole unit')
        self.assertEqual(tracker.tasks['01.02'].disposition, 'rejected')
        self.assertEqual(len(tracker.state['planning_events']), 1)
        self.assertEqual(tracker.units['unit:together'], ['01.01', '01.02'])

    def test_idempotent_repeats_and_explicit_reason_amendments_are_not_completion(self):
        initial = self.reject('--reason', 'Initial rejection', '--request-id', 'decision-1')
        before = managed(self.root)
        for options in ([], ['--request-id', 'decision-1'], ['--request-id', 'unused']):
            repeated = self.reject('--reason', '  Initial rejection  ', *options)
            self.assertFalse(repeated['changed'])
            self.assertEqual(managed(self.root), before)
        self.refused('idea', '--to', 'rejected', code='invalid_arguments')
        self.refused('idea', '--to', 'rejected', '--reason', 'Changed reason', code='conflict')
        note_task(self.root, 'idea', message='New observation does not amend a decision.')
        self.assertEqual(Tracker(self.root).status('idea')['planning_decision']['reason'], 'Initial rejection')
        result = self.reject('--reason', 'Changed reason', '--amend-reason', '--request-id', 'decision-2')
        tracker, detail = self.assert_rejected('01.01', 'Changed reason')
        self.assertEqual(result['event']['kind'], 'reason_amendment')
        self.assertEqual([e['reason'] for e in detail['planning_history']], ['Initial rejection', 'Changed reason'])
        self.assertNotEqual(result['operation_id'], initial['operation_id'])
        self.refused('idea', '--to', 'rejected', '--reason', 'Initial rejection', '--request-id', 'decision-1', code='conflict')
        self.assertEqual(tracker.state['completions'], {})

    def test_mixed_source_batch_retains_unchanged_rejection_reason(self):
        self.reject('--reason', 'Already rejected')
        add_task(self.root, '02.01', title='Review item', disposition='unplanned', reason='Review first')
        add_task(self.root, '03.01', title='Planned item')
        result = self.change('03.01', '--also', '02.01', 'idea', '--to', 'rejected',
                             '--reason', 'Reject new participants', '--request-id', 'mixed-reject')
        self.assertEqual(result['unchanged_targets'], ['01.01'])
        tracker = self.strict()
        self.assertEqual(tracker.status('idea')['planning_decision']['reason'], 'Already rejected')
        self.assertEqual(tracker.status('02.01')['planning_decision']['reason'], 'Reject new participants')
        before = managed(self.root)
        self.assertTrue(self.change('03.01', '--also', '02.01', 'idea', '--to', 'rejected',
            '--reason', 'Reject new participants', '--request-id', 'mixed-reject')['already_applied'])
        self.assertEqual(managed(self.root), before)

    def test_rejected_creation_preserves_raw_record_and_records_one_creation_event(self):
        before = Tracker(self.root)
        with forbid_providers():
            created = add_task(self.root, '08.001', title='Rejected café 雪', description='Exact feature\r\n\r\nRetain this.',
                disposition='rejected', reason='  Not suitable\r\nKeep rationale.  ', labels=['Research'],
                aliases=['discarded-option'], model_override=deepcopy(PAIR), requires=['01.01'], priority=0)
            tracker, detail = self.assert_rejected('08.001', 'Not suitable\r\nKeep rationale.')
        self.assertEqual(created.added_task, '08.001')
        self.assertEqual(detail['model_override'], PAIR)
        self.assertEqual(detail['labels'], ['research'])
        event, = detail['planning_history']
        self.assertEqual(event['kind'], 'creation')
        self.assertEqual(event['changes']['08.001'], {'before': None, 'after': 'rejected', 'changed': True})
        self.assertEqual(event['source_context']['creation']['disposition'], 'rejected')
        self.assertEqual(event['source_context']['request']['disposition'], 'rejected')
        self.assertEqual(tracker.resolve_id('discarded-option'), '08.001')
        self.assertEqual(tracker.file_bytes('done'), before.file_bytes('done'))
        self.assertNotIn('08.001', tracker.state['completions'])

    def test_rejected_creation_under_closed_group_and_parent_does_not_reopen_delivery(self):
        add_task(self.root, 'G01.1', title='Accepted gate')
        done_task(self.root, 'idea', message='Parent implementation is real.')
        done_task(self.root, 'G01.1', message='Previous scope passed.')
        before = Tracker(self.root)
        child = self.call('add', '--parent', 'idea', '--title', 'Rejected child', '--disposition', 'rejected', '--reason', 'No need')
        sibling = self.call('add', '--group', '01', '--title', 'Rejected sibling', '--disposition', 'rejected', '--reason', 'Not needed')
        tracker = self.strict()
        self.assertEqual(child['parent'], '01.01')
        self.assertTrue(tracker.tasks['G01.1'].done)
        self.assertEqual(tracker.state['completions'], before.state['completions'])
        self.assertEqual(tracker.file_bytes('done'), before.file_bytes('done'))
        self.assertEqual(tracker.edges['G01.1'], before.edges['G01.1'])
        for row in (child, sibling): self.assertEqual(row['delivery_membership'], EMPTY_MEMBERSHIP)

    def test_invalid_rejected_creations_never_reserve_identity_or_write_a_subset(self):
        cases = [dict(reason=None), dict(reason=' \u2003\t\n '), dict(reason='Bad\0reason'),
                 dict(reason='Good', in_sequence='missing'), dict(reason='Good', unit='wrong-unit'),
                 dict(reason='Good', aliases=['idea'])]
        edit_task(self.root, 'idea', changes={'unit': 'wrong-unit'})
        for options in cases:
            with self.subTest(options=options):
                before = managed(self.root)
                with self.assertRaises(TaskError):
                    add_task(self.root, title='Rejected capture', disposition='rejected', **options)
                self.assertEqual(managed(self.root), before)
        with self.assertRaises(TaskError):
            add_task(self.root, 'G02.1', title='Not a rejectable feature', disposition='rejected', reason='No')
        result = add_task(self.root, title='Fresh ID', disposition='rejected', reason='Not implementing')
        self.assertEqual(result.added_task, '01.02')
        self.assert_rejected('01.02', 'Not implementing')

    def test_unknown_aliases_duplicate_targets_and_gate_targets_are_atomic_refusals(self):
        add_task(self.root, 'G01.1', title='Gate object')
        for words in (['no-such-alias'], ['01.999'], ['G01.1'], ['idea', '--also', 'no-such-alias'],
                      ['idea', '--also', '01.01'], ['idea', '--clear-selection', 'no-such-alias']):
            with self.subTest(words=words):
                self.refused(*words, '--to', 'rejected', '--reason', 'No implementation')
        self.strict()

    def test_all_rejected_queue_and_review_never_assert_success_or_implicit_reconsideration(self):
        self.reject('--reason', 'Not implementing')
        before = managed(self.root)
        with forbid_providers():
            summary = self.call('status')
            self.assertEqual(summary['disposition_counts'], {'planned': 0, 'unplanned': 0, 'rejected': 1})
            self.assertEqual(self.call('status', '--review')['matched'], 0)
            self.assertEqual(self.call('status', '--disposition', 'rejected')['matched'], 1)
            self.assertEqual(self.call('plan', '--include-optional')['forecast'], [])
            self.assertIsNone(self.call('next', '--include-optional')['task'])
            for command in ('next', 'plan'):
                code, out, err = invoke(self.root, command, '--id', human=True)
                self.assertEqual((code, out, err), (0, 'no_task\n', ''))
            for command in ('select', 'defer', 'done'):
                options = ['--message', 'Not success'] if command == 'done' else ['--reason', 'Not permission']
                self.call(command, 'idea', '--include-optional', *options, expected=2)
            # 27.02: only an explicit disposition request reconsiders. A preview
            # names the retained rejection and writes nothing.
            for target in ('planned', 'unplanned'):
                extra = ['--group-only'] if target == 'planned' else []
                preview = self.change('idea', '--to', target, '--reason', 'Explicit reconsideration',
                                      '--dry-run', *extra)
                self.assertTrue(preview['can_apply'])
                self.assertEqual([(r['task'], r['to'], r['rejection_reason']) for r in preview['reconsideration']],
                                 [('01.01', target, 'Not implementing')])
        self.assertEqual(managed(self.root), before)

    def test_previews_do_not_allocate_decision_identity_or_recover_or_write(self):
        before = managed(self.root)
        with forbid_providers(), mock.patch('queuetie.unplanned_creation.uuid.uuid4', side_effect=AssertionError('UUID')):
            preview = self.call('add', '--title', 'Not committed', '--disposition', 'rejected', '--reason', 'No need', '--dry-run')
        self.assertEqual(preview['planning']['after'], 'rejected')
        self.assertIsNone(preview['planning']['operation_id'])
        self.assertFalse(preview['completion_evidence'])
        self.assertEqual(managed(self.root), before)
        preview = self.reject('--reason', 'Not needed', '--dry-run')
        self.assertTrue(preview['can_apply'])
        self.assertIsNone(preview['event'])
        self.assertFalse(preview['event_identity_reserved'])
        self.assertEqual(managed(self.root), before)
