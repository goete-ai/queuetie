"""26.02: real public commitment commands, exact effects and fresh placement."""
from copy import deepcopy
from datetime import date
from unittest import mock

from queuetie.commitments import disposition_tasks
from queuetie.disposition_operations import transition_tasks
from queuetie.notes import note_task
from queuetie.operations import add_task, change_state, done_task, edit_task
from queuetie.sequence_ops import change_sequence
from queuetie.tracker import Tracker
from disposition_storage_support import managed, forbid_providers, PAIR
from unplanned_commitment_support import CommitmentCase, invoke


class UnplannedCommitmentCLITests(CommitmentCase):
    def test_public_preview_is_the_native_proposal_and_preserves_every_input(self):
        note_task(self.root, 'idea', message='Observation, not a decision.')
        before = managed(self.root)
        with forbid_providers():
            _, native = transition_tasks(self.root, ['idea'], 'unplanned', reason='Review', dry_run=True)
            public = self.change('idea', '--to', 'unplanned', '--reason', 'Review', '--dry-run')
        for key in ('changes', 'placement', 'required_actions', 'impact', 'catalogue_diff'):
            self.assertEqual(public[key], native[key])
        self.assertEqual(len(public['revision']), 64)
        self.assertTrue(public['can_apply'])
        self.assertIsNone(public['event'])
        self.assertFalse(public['event_identity_reserved'])
        self.assertFalse(public['completion_evidence'])
        self.assertEqual(managed(self.root), before)

    def test_withdrawal_keeps_identity_prose_models_notes_and_review_visibility(self):
        note_task(self.root, 'idea', message='Retained observation.')
        original = Tracker(self.root)
        with forbid_providers():
            result = self.change('idea', '--to', 'unplanned', '--reason', 'Review before delivery')
            detail = self.call('status', 'idea')
            forecast = self.call('plan', '--include-optional')
            next_ = self.call('next', '--include-optional')
        tracker = self.strict()
        self.assertTrue(result['changed'])
        self.assertEqual(result['tasks'], ['01.01'])
        self.assertEqual(detail['disposition'], 'unplanned')
        self.assertFalse(detail['selectable'])
        self.assertEqual(detail['model_override'], PAIR)
        self.assertEqual(tracker.tasks['01.01'].description, original.tasks['01.01'].description)
        self.assertEqual(tracker.state['notes'], original.state['notes'])
        self.assertEqual(tracker.config.done.read_bytes(), original.file_bytes('done'))
        self.assertEqual(forecast['forecast'], [])
        self.assertIsNone(next_['task'])
        self.assertIn('01.01', tracker.markdown())
        self.assertIn('Unplanned review', tracker.markdown())
        for command in ('select', 'defer', 'done'):
            before = managed(self.root)
            words = [command, 'idea', '--include-optional']
            if command == 'done': words += ['-m', 'Not evidence']
            if command in ('defer', 'select'): words += ['--reason', 'Not consent to plan']
            self.call(*words, expected=2)
            self.assertEqual(managed(self.root), before)

    def test_selected_sequence_member_requires_exact_named_selection_detach_and_gate_consent(self):
        add_task(self.root, 'G01.1', title='Acceptance')
        change_sequence(self.root, 'add', 'delivery', title='Delivery', items=['01.01', 'G01.1'])
        change_state(self.root, 'select', ident='idea')
        preview = self.change('idea', '--to', 'unplanned', '--reason', 'Review', '--dry-run')
        self.assertFalse(preview['can_apply'])
        self.assertEqual(preview['missing_actions'], dict(clear_selection=['01.01'], cancel_deferrals=[],
                         detach=['01.01'], acknowledge_gates=['G01.1'], reopen=[]))
        self.assertIn('catalogue_diff', preview)
        self.refused('idea', '--to', 'unplanned', '--reason', 'Review', code='conflict')
        args = ['idea', '--to', 'unplanned', '--reason', 'Review', '--clear-selection', 'idea',
                '--detach-from-sequence', 'idea', '--acknowledge-gate', 'G01.1', '--request-id', 'withdraw']
        reviewed = self.change(*args, '--dry-run')
        applied = self.change(*args, '--expected-revision', reviewed['revision'])
        before = managed(self.root)
        retry = self.change(*args, '--expected-revision', reviewed['revision'])
        self.assertTrue(retry['already_applied'])
        self.assertEqual(applied['operation_id'], retry['operation_id'])
        self.assertEqual(managed(self.root), before)
        final = self.strict()
        self.assertIsNone(final.state['current'])
        self.assertEqual(final.sequences['delivery'].items, ('G01.1',))
        self.assertFalse(final.tasks['G01.1'].done)
        self.assertEqual(final.status('01.01')['delivery_membership']['group_gates'], [])

    def test_reason_noops_amendments_and_unused_keys_do_not_duplicate_decisions(self):
        first = self.change('idea', '--to', 'unplanned', '--reason', 'Review', '--request-id', 'first')
        before = managed(self.root)
        for args in ([], ['--reason', '  Review  '], ['--reason', 'Review', '--request-id', 'unused']):
            result = self.change('01.01', '--to', 'unplanned', *args)
            self.assertFalse(result['changed'])
            self.assertEqual(managed(self.root), before)
        self.refused('idea', '--to', 'unplanned', '--reason', 'Different reason', code='conflict')
        amended = self.change('idea', '--to', 'unplanned', '--reason', 'Different reason', '--amend-reason', '--request-id', 'unused')
        self.assertNotEqual(amended['operation_id'], first['operation_id'])
        self.assertEqual(amended['event']['kind'], 'reason_amendment')
        self.refused('idea', '--to', 'unplanned', '--reason', 'Review', '--request-id', 'first', code='conflict')
        self.assertEqual(len(self.strict().state['planning_events']), 2)

    def test_fresh_group_commitment_never_restores_old_sequence_selection_or_deferral(self):
        change_sequence(self.root, 'add', 'old', title='Old placement', items=['01.01'])
        self.call('defer', 'idea', '--reason', 'Wait before delivery')
        self.change('idea', '--to', 'unplanned', '--reason', 'Withdraw',
                    '--detach-from-sequence', 'idea', '--cancel-deferral', 'idea')
        self.refused('idea', '--to', 'planned', '--reason', 'New commitment')
        result = self.change('idea', '--to', 'planned', '--reason', 'New commitment', '--group-only')
        tracker = self.strict()
        self.assertTrue(result['changed'])
        self.assertEqual(tracker.sequences['old'].items, ())
        self.assertIsNone(tracker.state['current'])
        self.assertEqual(tracker.state['deferrals'], {})
        self.assertEqual(tracker.tasks['01.01'].disposition, 'planned')
        self.assertEqual(tracker.state['deferral_events'][-1]['operation'], 'undefer')

    def test_fresh_sequence_batch_preserves_explicit_order_and_keyed_retry(self):
        add_task(self.root, '02.01', title='Anchor', aliases=['anchor'])
        add_task(self.root, '03.01', title='Other idea', disposition='unplanned')
        self.change('idea', '--to', 'unplanned', '--reason', 'Review')
        change_sequence(self.root, 'add', 'delivery', title='Delivery', items=['02.01'])
        args = ['03.01', '--also', 'idea', '--to', 'planned', '--reason', 'Fresh block',
                '--in-sequence', 'delivery', '--before-item', 'anchor', '--request-id', 'fresh.block']
        with forbid_providers():
            result = self.change(*args)
            before = managed(self.root)
            retry = self.change(*args)
        self.assertEqual(self.strict().sequences['delivery'].items, ('03.01', '01.01', '02.01'))
        self.assertTrue(retry['already_applied'])
        self.assertEqual(retry['operation_id'], result['operation_id'])
        self.assertEqual(managed(self.root), before)

    def test_start_end_before_and_after_are_explicit_fresh_positions(self):
        add_task(self.root, '02.01', title='Anchor', aliases=['anchor'])
        change_sequence(self.root, 'add', 'delivery', title='Delivery', items=['02.01'])
        for flag, operand, expected in (('--at-start', [], ('01.01','02.01')),
                                      ('--at-end', [], ('02.01','01.01')),
                                      ('--before-item', ['anchor'], ('01.01','02.01')),
                                      ('--after-item', ['anchor'], ('02.01','01.01'))):
            with self.subTest(position=flag):
                actions = ['--detach-from-sequence','idea'] if '01.01' in Tracker(self.root).sequence_membership else []
                self.change('idea', '--to', 'unplanned', '--reason', 'Review', *actions)
                self.change('idea', '--to', 'planned', '--reason', 'Explicit placement', '--in-sequence','delivery',flag,*operand)
                self.assertEqual(Tracker(self.root).sequences['delivery'].items, expected)
        self.strict()

    def test_mixed_batch_keeps_unchanged_companion_reason_and_retry_placement(self):
        add_task(self.root, '02.01', title='Companion')
        self.change('idea', '--to', 'unplanned', '--reason', 'Earlier reason')
        result = self.change('02.01', '--also', 'idea', '--to', 'unplanned', '--reason', 'Withdraw companion')
        self.assertEqual(result['unchanged_targets'], ['01.01'])
        self.assertEqual(self.call('status', 'idea')['planning_decision']['reason'], 'Earlier reason')
        self.change('02.01', '--to', 'planned', '--reason', 'Already planned companion', '--group-only')
        args = ['idea','--also','02.01','--to','planned','--reason','New commitment','--group-only','--request-id','mixed']
        result = self.change(*args)
        self.assertEqual(result['placement'], {'01.01':'group-only'})
        before = managed(self.root)
        self.assertTrue(self.change(*args)['already_applied'])
        self.assertEqual(managed(self.root), before)
        self.assertEqual(self.call('status', '02.01')['planning_decision']['reason'], 'Already planned companion')

    def test_explicit_incoming_requires_and_after_need_the_whole_withdrawal_set(self):
        for ident, field in [('02.01','requires'),('03.01','after')]:
            add_task(self.root, ident, title='Dependent', **{field:['01.01']})
        self.refused('idea','--to','unplanned','--reason','Incomplete withdrawal')
        self.refused('idea','--also','02.01','--to','unplanned','--reason','Still incomplete')
        self.change('idea','--also','02.01','--also','03.01','--to','unplanned','--reason','Complete withdrawal')
        self.refused('02.01','--to','planned','--reason','Prerequisite not planned','--group-only')
        self.change('idea','--also','02.01','03.01','--to','planned','--reason','Complete commitment','--group-only')
        tracker = self.strict()
        self.assertEqual(tracker.tasks['02.01'].metadata['requires'], ['01.01'])
        self.assertEqual(tracker.tasks['03.01'].metadata['after'], ['01.01'])

    def test_joint_unit_requires_whole_batch_and_group_only_reentry(self):
        edit_task(self.root,'idea',changes={'unit':'joint'})
        add_task(self.root,'01.02',title='Joint partner',unit='joint')
        error = self.refused('idea','--to','unplanned','--reason','Partial unit')
        self.assertEqual(error['details']['reason'], 'partial_unit')
        self.change('idea','--also','01.02','--to','unplanned','--reason','Whole unit')
        self.refused('idea','--to','planned','--reason','Partial unit','--group-only')
        change_sequence(self.root,'add','delivery',title='Delivery',items=[])
        self.refused('idea','--also','01.02','--to','planned','--reason','Invalid unit placement',
                     '--in-sequence','delivery','--at-start')
        self.change('idea','--also','01.02','--to','planned','--reason','Whole commitment','--group-only')
        self.strict()

    def test_completed_withdrawal_reopens_exact_scope_without_rewriting_success(self):
        add_task(self.root,'G01.1',title='Acceptance')
        done_task(self.root,'idea',message='Actual earlier implementation.')
        done_task(self.root,'G01.1',message='Actual earlier acceptance.')
        old = Tracker(self.root)
        journal, ledger = old.file_bytes('done'), deepcopy(old.state['completions'])
        preview = self.change('idea','--to','unplanned','--reason','Correct commitment','--dry-run')
        self.assertEqual(set(preview['required_actions']['reopen']), {'01.01','G01.1'})
        self.refused('idea','--to','unplanned','--reason','Incomplete correction','--reopen','idea')
        self.change('idea','--to','unplanned','--reason','Explicit correction',
                    '--reopen','idea','G01.1','--acknowledge-gate','G01.1')
        tracker = self.strict()
        self.assertEqual(tracker.config.done.read_bytes(),journal)
        self.assertEqual(tracker.state['completions'],ledger)
        self.assertFalse(tracker.tasks['01.01'].done)
        self.assertFalse(tracker.tasks['G01.1'].done)
        self.assertEqual(tracker.state['lifecycle'][-1]['operation'],'reopen')

    def test_joining_a_closed_gate_requires_explicit_reopen_and_gate_scope_consent(self):
        add_task(self.root,'01.02',title='Review idea',disposition='unplanned')
        add_task(self.root,'G01.1',title='Acceptance')
        done_task(self.root,'idea',message='Actual implementation.')
        done_task(self.root,'G01.1',message='Actual acceptance.')
        old = Tracker(self.root)
        self.refused('01.02','--to','planned','--reason','Fresh scope','--group-only')
        self.change('01.02','--to','planned','--reason','Fresh scope','--group-only',
                    '--acknowledge-gate','G01.1','--reopen','G01.1')
        tracker = self.strict()
        self.assertTrue(tracker.tasks['01.01'].done)
        self.assertFalse(tracker.tasks['G01.1'].done)
        self.assertEqual(tracker.config.done.read_bytes(),old.file_bytes('done'))

    def test_expired_deferral_stays_planned_until_explicitly_withdrawn(self):
        with mock.patch('queuetie.clock.today_utc',return_value=date(2030,1,1)):
            self.call('defer','idea','--reason','Future hold','--until','2030-01-02')
            self.assertEqual(self.call('status','idea')['disposition'],'planned')
        with mock.patch('queuetie.clock.today_utc',return_value=date(2030,1,3)):
            detail = self.call('status','idea')
            self.assertEqual(detail['disposition'],'planned')
            self.assertFalse(detail['deferred'])
            self.refused('idea','--to','unplanned','--reason','Withdraw expired hold')
            self.change('idea','--to','unplanned','--reason','Withdraw expired hold','--cancel-deferral','idea')
        with mock.patch('queuetie.clock.today_utc',return_value=date(2040,1,1)):
            self.call('sync')
            self.assertEqual(self.call('status','idea')['disposition'],'unplanned')
            self.assertIsNone(self.call('next','--include-optional')['task'])
            self.assertNotIn('01.01',Tracker(self.root).state['deferrals'])
        self.strict()

    def test_optional_fresh_commitment_needs_inclusion_but_withdrawal_does_not(self):
        from queuetie.operations import initialize
        initialize(self.root,optional_groups=['90'])
        add_task(self.root,'90.01',title='Optional')
        self.change('90.01','--to','unplanned','--reason','Review optional')
        self.refused('90.01','--to','planned','--reason','Commit optional','--group-only')
        self.change('90.01','--to','planned','--reason','Commit optional','--group-only','--include-optional')
        self.call('check','--generated','--strict-evidence','--include-optional')
        self.call('sync')
        self.strict()

    def test_rejection_workflows_are_not_implicitly_exposed_by_unplanned_commands(self):
        transition_tasks(self.root,['idea'],'rejected',reason='Historical rejection')
        # 27.02: reconsideration is explicit; reasonless requests are refused.
        for target in ('planned','unplanned'):
            extra = ['--group-only'] if target == 'planned' else []
            self.refused('idea','--to',target,*extra,code='invalid_arguments')
            preview = self.change('idea','--to',target,'--reason','Would reconsider','--dry-run',*extra)
            self.assertEqual(preview['reconsideration'][0]['rejection_reason'],'Historical rejection')
        # 27.01 exposes rejection, but a changed reason still requires named consent.
        self.refused('idea','--to','rejected','--reason','Separate workflow',code='conflict')
        self.strict()

    def test_rejected_prerequisite_is_not_satisfied_or_silently_reconsidered(self):
        add_task(self.root,'02.01',title='Rejected prerequisite')
        transition_tasks(self.root,['02.01'],'rejected',reason='Not implementing')
        self.change('idea','--to','unplanned','--reason','Review')
        edit_task(self.root,'idea',changes={'requires':['02.01']})
        self.refused('idea','--to','planned','--reason','Invalid prerequisite','--group-only')
        self.assertEqual(Tracker(self.root).tasks['02.01'].disposition,'rejected')
        self.strict()

    def test_same_state_cannot_smuggle_placement_actions_or_reopen(self):
        self.refused('idea','--to','planned','--group-only')
        self.refused('idea','--to','planned','--clear-selection','idea')
        self.refused('idea','--to','planned','--reason','No prior decision','--amend-reason')
        self.change('idea','--to','unplanned','--reason','Review')
        self.refused('idea','--to','unplanned','--cancel-deferral','idea')
        self.strict()

    def test_duplicate_aliases_gate_targets_retired_and_unknown_targets_publish_nothing(self):
        self.refused('idea','--also','01.01','--to','unplanned','--reason','Duplicate',code='invalid_arguments')
        self.refused('idea','--to','unplanned','--reason','Duplicate actions',
                     '--clear-selection','idea','01.01',code='invalid_arguments')
        add_task(self.root,'G01.1',title='Acceptance')
        self.refused('G01.1','--to','unplanned','--reason','No gate disposition')
        self.refused('missing','--to','unplanned','--reason','Unknown')
        self.call('remove','idea')
        self.refused('idea','--to','unplanned','--reason','Retired')
        self.strict()

    def test_plan_remains_a_read_only_forecast_and_human_output_escapes_controls(self):
        before = managed(self.root)
        self.call('plan')
        self.call('plan','idea',expected=2)
        reason = 'Review café\nnext line\x1b[31m\u202e'
        code, out, err = invoke(self.root,'disposition','idea','--to','unplanned','--reason',reason,'--dry-run',human=True)
        self.assertEqual((code,err),(0,''))
        self.assertIn('not completion',out)
        self.assertIn('Review revision:',out)
        self.assertNotIn('\x1b',out)
        self.assertNotIn('\u202e',out)
        self.assertIn('next line',out)
        self.assertEqual(managed(self.root),before)
