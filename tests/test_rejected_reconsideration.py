"""27.02: explicit, reversible reconsideration of rejected features.

Reconsidering into unplanned restores review visibility only; into planned it is
a fresh commitment with explicit placement and every ordinary check. Earlier
rejections stay in history, stale holds/positions/receipts are never revived,
and late input changes refuse publication. Providers never run.
"""
import json

from queuetie.disposition_operations import transition_tasks
from queuetie.operations import add_task
from disposition_storage_support import forbid_providers, managed
from unplanned_commitment_support import CommitmentCase, invoke


class RejectedReconsiderationTests(CommitmentCase):
    def setUp(self):
        super().setUp()
        add_task(self.root, '01.02', title='Anchor')
        self.call('add', '--sequence', 'work', '--title', 'Work', '--items', '01.02')

    def reject(self, ident='idea', reason='Not implementing', *extra):
        return self.change(ident, '--to', 'rejected', '--reason', reason, *extra)

    def history_reasons(self, ident='01.01'):
        events = self.call('status', ident, '--history')['planning_history']
        return [(e['change']['before'], e['change']['after'], e['reason']) for e in events]

    def test_rejected_to_unplanned_to_planned_keeps_history_and_commits_freshly(self):
        self.reject()
        with forbid_providers():
            back = self.change('idea', '--to', 'unplanned', '--reason', 'Worth another look')
        self.assertEqual(back['reconsideration'][0]['rejection_reason'], 'Not implementing')
        status = self.call('status', 'idea')
        self.assertEqual(status['disposition'], 'unplanned')
        self.assertEqual(status['delivery_membership'], dict(group_gates=[], sequence=None))
        self.assertFalse(status['selectable'])
        self.assertEqual(self.call('status', '--review')['matched'], 1)
        self.assertNotIn('01.01', [t for row in self.call('plan')['forecast'] for t in row['tasks']])
        # Unplanned to planned is the ordinary fresh commitment.
        self.refused('idea', '--to', 'planned', '--reason', 'Commit now', code='conflict')  # no placement
        self.change('idea', '--to', 'planned', '--reason', 'Commit now', '--in-sequence', 'work', '--at-end')
        self.assertEqual(self.call('status', '--sequence', 'work')['items'], ['01.02', '01.01'])
        self.assertEqual(self.history_reasons(), [
            ('planned', 'rejected', 'Not implementing'), ('rejected', 'unplanned', 'Worth another look'),
            ('unplanned', 'planned', 'Commit now')])
        self.strict()

    def test_direct_reconsideration_to_planned_requires_explicit_fresh_placement(self):
        self.call('edit', '--sequence', 'work', '--items', '01.01', '01.02')
        self.reject('idea', 'Dropped', '--detach-from-sequence', '01.01')
        self.assertEqual(self.call('status', '--sequence', 'work')['items'], ['01.02'])
        before = managed(self.root)
        self.refused('idea', '--to', 'planned', '--reason', 'Back again', code='conflict')  # no placement
        self.assertEqual(managed(self.root), before)
        report = self.change('idea', '--to', 'planned', '--reason', 'Back again', '--in-sequence', 'work', '--at-end')
        self.assertEqual(report['reconsideration'][0]['to'], 'planned')
        # The fresh position is the explicit one, not the stale earlier start.
        self.assertEqual(self.call('status', '--sequence', 'work')['items'], ['01.02', '01.01'])
        self.assertEqual(self.call('status', 'idea')['delivery_membership']['sequence'],
                         dict(sequence='work', position=1))
        self.strict()

    def test_repeated_cycles_retain_every_reason_and_equivalent_repeats_are_safe(self):
        reasons = []
        for round_ in range(3):
            self.reject('idea', f'Rejected {round_}')
            first = self.change('idea', '--to', 'unplanned', '--reason', f'Revisit {round_}',
                                '--request-id', f'revisit-{round_}')
            again = self.change('idea', '--to', 'unplanned', '--reason', f'Revisit {round_}',
                                '--request-id', f'revisit-{round_}')
            self.assertTrue(again['already_applied'])
            self.assertEqual(again['operation_id'], first['operation_id'])
            self.assertEqual(again['reconsideration'], first['reconsideration'])
            same = self.change('idea', '--to', 'unplanned', '--reason', f'Revisit {round_}')
            self.assertFalse(same['changed'])
            reasons += [f'Rejected {round_}', f'Revisit {round_}']
        self.assertEqual([r for _, _, r in self.history_reasons()], reasons)
        # A reused request ID with a different request is refused before publication.
        before = managed(self.root)
        error = self.refused('idea', '--to', 'rejected', '--reason', 'Different', '--request-id', 'revisit-0')
        self.assertEqual(error['details']['reason'], 'stale_retry')
        self.assertEqual(managed(self.root), before)
        self.strict()

    def test_holds_selections_and_completion_receipts_are_not_revived(self):
        self.call('select', 'idea')
        self.reject('idea', 'Not now', '--clear-selection', '01.01')
        self.change('idea', '--to', 'planned', '--reason', 'Fresh commitment', '--group-only')
        self.assertIsNone(self.call('status')['current'])
        self.call('defer', 'idea', '--reason', 'Wait for review')
        self.reject('idea', 'Not yet', '--cancel-deferral', '01.01')
        self.change('idea', '--to', 'planned', '--reason', 'Fresh again', '--group-only')
        self.assertEqual(self.call('status', 'idea')['deferrals'], [])
        # A completed feature rejected with an explicit reopen comes back pending.
        add_task(self.root, '03.01', title='Shipped once')
        self.call('done', '03.01', '--message', 'Delivered once')
        journal = (self.root / 'DONE.md').read_bytes()
        self.change('03.01', '--to', 'rejected', '--reason', 'Withdrawn', '--reopen', '03.01')
        self.change('03.01', '--to', 'planned', '--reason', 'Wanted again', '--group-only')
        self.assertFalse(self.call('status', '03.01')['complete'])
        self.assertEqual((self.root / 'DONE.md').read_bytes(), journal)
        self.strict()

    def test_retired_and_restored_rejected_items_need_explicit_reconsideration(self):
        self.reject()
        self.call('remove', 'idea')
        before = managed(self.root)
        error = self.refused('01.01', '--to', 'unplanned', '--reason', 'Retired')
        self.assertEqual(error['details']['reason'], 'retired_target')
        self.assertEqual(managed(self.root), before)
        self.call('restore', '01.01')
        self.assertEqual(self.call('status', '01.01')['disposition'], 'rejected')
        self.change('01.01', '--to', 'unplanned', '--reason', 'Restored and reconsidered')
        self.assertEqual(self.call('status', '01.01')['disposition'], 'unplanned')
        self.strict()

    def test_note_edit_and_inspection_never_reconsider(self):
        self.reject()
        with forbid_providers():
            self.call('note', 'idea', '--message', 'Still interesting')
            self.call('edit', 'idea', '--title', 'Renamed idea')
            self.call('status', 'idea', '--history')
            self.call('plan')
        self.assertEqual(self.call('status', 'idea')['disposition'], 'rejected')

    def test_changed_target_or_configuration_refuses_a_reviewed_revision(self):
        self.reject()
        preview = self.change('idea', '--to', 'planned', '--reason', 'Reviewed', '--group-only', '--dry-run')
        self.call('edit', 'idea', '--requires', '01.02')
        before = managed(self.root)
        error = self.refused('idea', '--to', 'planned', '--reason', 'Reviewed', '--group-only',
                             '--expected-revision', preview['revision'])
        self.assertEqual(error['details']['reason'], 'stale_revision')
        self.assertEqual(managed(self.root), before)
        preview = self.change('idea', '--to', 'unplanned', '--reason', 'Reviewed', '--dry-run')
        config = self.root / 'queuetie.toml'
        config.write_text(config.read_text() + '\n# reviewed configuration changed\n')
        before = managed(self.root)
        self.refused('idea', '--to', 'unplanned', '--reason', 'Reviewed', '--expected-revision', preview['revision'])
        self.assertEqual(managed(self.root), before)
        self.assertEqual(self.call('status', 'idea')['disposition'], 'rejected')

    def test_batch_failures_publish_nothing(self):
        add_task(self.root, '02.01', title='Second idea')
        transition_tasks(self.root, ['idea', '02.01'], 'rejected', reason='Both rejected')
        self.call('remove', '02.01')
        before = managed(self.root)
        self.refused('idea', '--also', '02.01', '--to', 'unplanned', '--reason', 'Batch')
        self.refused('idea', '--also', '99.99', '--to', 'unplanned', '--reason', 'Batch')
        self.refused('idea', '--also', 'idea', '--to', 'unplanned', '--reason', 'Batch')
        self.assertEqual(managed(self.root), before)
        self.assertEqual(self.call('status', 'idea')['disposition'], 'rejected')

    def test_accompanying_move_reconsiders_into_an_explicit_sequence_position(self):
        self.reject()
        request = dict(targets=['01.01'], source={'01.01': None}, destination='work', position=0,
                       reason='Bring the idea back as work', request_id='move-back', include_optional=False,
                       actions=dict(acknowledge_gates=[], reopen=[], clear_selection=[], cancel_deferrals=[]),
                       planning=dict(targets=['01.01'], disposition='planned', reason='Reconsidered by move'))
        path = self.root.parent / 'move.json'
        path.write_text(json.dumps(request))
        code, out, err = invoke(self.root, 'move', '--request-file', str(path))
        self.assertEqual(code, 0, out + err)
        self.assertEqual(self.call('status', '--sequence', 'work')['items'], ['01.01', '01.02'])
        self.assertEqual(self.history_reasons()[-2:], [
            ('planned', 'rejected', 'Not implementing'), ('rejected', 'planned', 'Reconsidered by move')])
        self.strict()
