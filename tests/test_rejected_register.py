"""27.03: rejected decisions as a separate searchable register.

`status --rejected` lists live rejected identities with their current reason and
every retained decision, composes with the inventory filters and pagination, and
never presents rejected work as review, pending implementation, delivery or an
archive. Reading it is read-only and provider-free.
"""
import json

from queuetie.disposition_operations import transition_tasks
from queuetie.operations import add_task
from disposition_storage_support import PAIR, forbid_providers, managed
from unplanned_commitment_support import CommitmentCase, invoke


class RejectedRegisterTests(CommitmentCase):
    def register(self, *words, expected=0):
        return self.call('status', '--rejected', *words, expected=expected)

    def human(self, *words):
        code, out, err = invoke(self.root, 'status', '--rejected', *words, human=True)
        self.assertEqual((code, err), (0, ''), out + err)
        return out

    def test_empty_and_all_rejected_projects_have_honest_summaries(self):
        empty = self.register()
        self.assertEqual((empty['inventory_scope'], empty['rejected_count'], empty['matched'], empty['items']),
                         ('live-rejected', 0, 0, []))
        self.assertIn('No rejected decisions.', self.human())
        transition_tasks(self.root, ['idea'], 'rejected', reason='Only feature declined')
        report = self.register()
        self.assertEqual([row['task'] for row in report['items']], ['01.01'])
        self.assertEqual(self.call('status', '--review')['matched'], 0)
        code, out, err = invoke(self.root, 'next', '--id', human=True)
        self.assertEqual((code, out, err), (0, 'no_task\n', ''))
        summary = self.call('status')
        self.assertEqual((summary['rejected_count'], summary['review_count']), (1, 0))
        code, out, _ = invoke(self.root, 'status', human=True)
        self.assertIn('Rejected register: `queuetie status --rejected', out)

    def test_mixed_dispositions_counts_pagination_and_id_output(self):
        for n in range(2, 7):
            add_task(self.root, f'01.0{n}', title=f'Feature {n}')
        transition_tasks(self.root, ['01.02', '01.03', '01.04'], 'rejected', reason='Batch declined')
        transition_tasks(self.root, ['01.05'], 'unplanned', reason='Under review')
        page = self.register('--limit', '2')
        self.assertEqual([row['task'] for row in page['items']], ['01.02', '01.03'])
        self.assertEqual((page['matched'], page['rejected_count'], page['next_offset']), (3, 3, 2))
        self.assertEqual(page['disposition_counts'], {'planned': 2, 'unplanned': 1, 'rejected': 3})
        self.assertTrue(all(row['disposition'] == 'rejected' and not row['selectable'] and not row['complete']
                            and row['delivery_membership'] == dict(group_gates=[], sequence=None)
                            for row in page['items']))
        code, out, err = invoke(self.root, 'status', '--rejected', '--id', '--offset', '2', human=True)
        self.assertEqual((code, out, err), (0, '01.04\n', ''))
        code, out, err = invoke(self.root, 'status', '--rejected', '--id', '--offset', '9', human=True)
        self.assertEqual((code, out, err), (0, '', ''))
        self.assertIn('No rows on this page; matching records still exist.', self.human('--offset', '9'))
        self.assertNotIn('01.05', [row['task'] for row in self.register('--limit', '10')['items']])

    def test_current_reason_history_and_cycles_after_amendments_and_reconsideration(self):
        transition_tasks(self.root, ['idea'], 'rejected', reason='First rejection')
        self.change('idea', '--to', 'unplanned', '--reason', 'Reconsidered')
        self.change('idea', '--to', 'rejected', '--reason', 'Second rejection')
        self.change('idea', '--to', 'rejected', '--reason', 'Clarified rejection', '--amend-reason')
        row, = self.register()['items']
        self.assertEqual(row['rejection']['reason'], 'Clarified rejection')
        self.assertEqual(row['rejection']['times_rejected'], 2)
        self.assertEqual([(e['before'], e['after'], e['kind'], e['reason']) for e in row['decision_history']], [
            ('planned', 'rejected', 'transition', 'First rejection'),
            ('rejected', 'unplanned', 'transition', 'Reconsidered'),
            ('unplanned', 'rejected', 'transition', 'Second rejection'),
            ('rejected', 'rejected', 'reason_amendment', 'Clarified rejection')])
        self.assertEqual([e['reason'] for e in self.call('status', 'idea', '--history')['planning_history']],
                         [e['reason'] for e in row['decision_history']])
        text = self.human()
        self.assertIn('Rejected 2 time(s); 3 earlier decision(s) retained:', text)
        self.assertIn('rejected -> unplanned: Reconsidered', text)

    def test_archived_decisions_stay_out_of_the_register_until_restored(self):
        transition_tasks(self.root, ['idea'], 'rejected', reason='Declined before archive')
        self.call('remove', 'idea')
        self.assertEqual(self.register()['items'], [])
        archived = self.call('status', '--disposition', 'rejected', '--state', 'removed')
        self.assertEqual([row['task'] for row in archived['items']], ['01.01'])
        self.call('restore', '01.01')
        row, = self.register()['items']
        self.assertEqual(row['rejection']['reason'], 'Declined before archive')
        self.assertEqual([e['reason'] for e in row['decision_history']], ['Declined before archive'])

    def test_filters_compose_with_search_aliases_labels_parents_and_models(self):
        add_task(self.root, '02.01', title='Parent theme')
        add_task(self.root, '02.02', title='Child café idea', parent='02.01', labels=['ux'])
        add_task(self.root, '02.03', title='Other', labels=['ux'])
        transition_tasks(self.root, ['idea', '02.02', '02.03'], 'rejected', reason='Declined')
        ids = lambda *words: [row['task'] for row in self.register(*words)['items']]
        self.assertEqual(ids('--search', 'CAFÉ'), ['01.01', '02.02'])
        self.assertEqual(ids('--label', 'ux'), ['02.02', '02.03'])
        self.assertEqual(ids('--parent', '02.01'), ['02.02'])
        self.assertEqual(ids('--model-provider', PAIR['provider']), ['01.01'])
        self.assertEqual(ids('--no-model'), ['02.02', '02.03'])
        self.assertEqual(ids('--label', 'ux', '--search', 'child'), ['02.02'])
        self.assertEqual(ids('--sort', 'title'), ['02.02', '02.03', '01.01'])
        self.assertIn('No matching rejected decisions.', self.human('--label', 'missing'))

    def test_unicode_and_controls_are_safe_in_human_and_exact_in_json(self):
        reason = 'Décliné \x1b[31mred\x1b[0m ‮evil‬'
        transition_tasks(self.root, ['idea'], 'rejected', reason=reason)
        row, = self.register()['items']
        self.assertEqual(row['rejection']['reason'], reason)
        text = self.human()
        self.assertNotIn('\x1b', text)
        self.assertNotIn('‮', text)
        self.assertIn('Retain café', text)

    def test_error_contracts_and_read_only_provider_free_guards(self):
        transition_tasks(self.root, ['idea'], 'rejected', reason='Declined')
        for words in (('--disposition', 'unplanned'), ('--state', 'removed'), ('--review',)):
            code, out, err = invoke(self.root, 'status', '--rejected', *words, human=True)
            self.assertEqual(code, 2, out + err)
        code, _, err = invoke(self.root, 'status', '--id', human=True)
        self.assertEqual(code, 2)
        self.assertIn('--review or --rejected', err)
        before = managed(self.root)
        with forbid_providers():
            self.register()
            self.register('--id')
            self.human()
        self.assertEqual(managed(self.root), before)
        self.strict()
