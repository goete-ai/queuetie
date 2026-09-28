"""Complete graph validation, exact claim impact and frozen 25.01 parity.

Abstract history strings in 25.01 are not imported as native journals. Frozen
cases qualify parsed graph/decision semantics; the native fixture below tests
actual retained completion cycles and closure evidence independently.
"""
from copy import copy, deepcopy
from dataclasses import replace
import json
from pathlib import Path
from unittest import mock

from queuetie.errors import TaskError
from queuetie.operations import change_state, edit_task
from queuetie.sequence_transfer_impact import analyze_graph, _union_paths
from queuetie.sequence_transfer_operations import transfer_tasks
from queuetie.sequence_transfers import ACTIONS, propose_transfer
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker
from queuetie.validation import check_project
from test_product import ProductCase
from sequence_transfer_support import fresh, managed, forbid_providers
from sequence_transfer_graph_support import task, world, closed_delivery

CORPUS = json.loads((Path(__file__).parent / 'fixtures/sequence_transfers/transfers.json').read_text())
WORLDS = {'gated', 'closed', 'completed_foreign', 'completed_prefix', 'selected', 'unit',
          'singleton_unit', 'dependency', 'after_dependency', 'diamond', 'explicit_gate',
          'organizational', 'optional'}


class TransferFrozenGraphTests(ProductCase):
    def check_case(self, case):
        data = CORPUS['worlds'][case['world']]
        tracker = world(self.root, data['tasks'], data['sequences'], current=data.get('current'),
                        optional_groups=data.get('optional_groups', []))
        request = deepcopy(case['request'])
        before, original = managed(self.root), deepcopy(request)
        expected = case['expected']
        with forbid_providers():
            if not expected['accepted']:
                for call in (lambda: propose_transfer(tracker, request),
                             lambda: transfer_tasks(self.root, request, dry_run=True),
                             lambda: transfer_tasks(self.root, request)):
                    with self.assertRaises(TaskError) as caught:
                        call()
                    self.assertEqual(caught.exception.details.get('reason'), expected['reason'])
                    self.assertEqual(managed(self.root), before)
                return
            pure = propose_transfer(tracker, request)
            _, preview = transfer_tasks(self.root, request, dry_run=True)
            required = {k: sorted(expected.get('required_actions', {}).get(k, [])) for k in ACTIONS}
            for report in (pure, preview):
                self.assertEqual(report['required_actions'], required)
                self.assertEqual(report['decisions_valid'], expected['can_apply'])
                self.assertEqual(report['changed'], expected['changed'])
                self.assertEqual(report['can_apply'], expected['can_apply'])
                self.assertTrue(report['associated_actions_supported'])
                self.assertTrue(report['graph_validation']['structural'])
                self.assertTrue(report['graph_validation']['completed_prefixes'])
                for pair in report['completed_prefixes'].values():
                    self.assertEqual(pair['after']['violations'], [])
            self.assertEqual(managed(self.root), before)
            self.assertEqual(request, original)
            if not preview['can_apply']:
                with self.assertRaises(TaskError) as caught:
                    transfer_tasks(self.root, request)
                self.assertEqual(caught.exception.details['reason'], 'reconciliation_required')
                self.assertEqual(caught.exception.details['required_actions'], required)
                self.assertEqual(managed(self.root), before)
            else:
                result, applied = transfer_tasks(self.root, request)
                self.assertEqual({n: list(s.items) for n, s in result.sequences.items()}, expected['sequences'])
                self.assertEqual(result.config.done.read_bytes(), before['DONE.md'][0])
                self.assertEqual(applied['required_actions'], required)
                self.assertEqual(applied['target_contexts'], preview['target_contexts'])
                for ident, old in tracker.tasks.items():
                    self.assertEqual(result.tasks[ident].metadata, old.metadata)
                    self.assertEqual(result.tasks[ident].done, old.done and ident not in required['reopen'])
                check_project(result, generated=True)


for _case in CORPUS['cases']:
    if _case['world'] in WORLDS and _case['request'].get('planning') is None:
        def bind(case):
            def test(self):
                self.check_case(case)
            return test
        setattr(TransferFrozenGraphTests, 'test_' + _case['id'], bind(_case))


class TransferGraphTests(ProductCase):
    def preview(self, tracker, targets, destination, position, **fields):
        request = fresh(tracker, targets, destination, position)
        request.update(fields)
        before = managed(self.root)
        with forbid_providers():
            report = propose_transfer(tracker, request)
        self.assertEqual(managed(self.root), before)
        return request, report

    def test_cross_sequence_diamond_preserves_explicit_edges_and_rebuilds_adjacency(self):
        tracker = world(self.root, [task('01.01'), task('02.01', requires=['01.01']),
                                   task('03.01', after=['01.01']), task('04.01', requires=['02.01', '03.01'])],
                        {'alpha': ['01.01', '02.01'], 'beta': ['03.01', '04.01']})
        request, report = self.preview(tracker, ['02.01'], 'beta', 1)
        self.assertTrue(report['can_apply'])
        self.assertEqual(report['required_actions'], {k: [] for k in ACTIONS})
        result, applied = transfer_tasks(self.root, request)
        self.assertEqual(result.edges['02.01'], {'01.01': ['requires'], '03.01': ['sequence beta']})
        self.assertEqual(result.edges['04.01'], {'02.01': ['requires', 'sequence beta'], '03.01': ['requires']})
        self.assertEqual(result.edges['03.01'], {'01.01': ['after']})
        self.assertEqual(applied['dependency_changes'], report['dependency_changes'])
        for ident in tracker.tasks:
            self.assertEqual(result.tasks[ident].metadata, tracker.tasks[ident].metadata)
        check_project(result, generated=True, strict_evidence=True)

    def test_unit_contraction_cycle_has_typed_member_and_edge_kind_witness(self):
        tracker = world(self.root, [task('01.01', unit='pair', requires=['02.01']),
                                   task('01.02', unit='pair'), task('02.01'),
                                   task('03.01', requires=['01.02'])],
                        {'alpha': ['02.01'], 'beta': ['03.01']})
        request = fresh(tracker, ['02.01'], 'beta', 1)
        original = managed(self.root)
        with self.assertRaises(TaskError) as caught:
            transfer_tasks(self.root, request, dry_run=True)
        self.assertEqual(caught.exception.details['reason'], 'dependency_cycle')
        self.assertEqual({(e['task'], e['prerequisite']) for e in caught.exception.details['cycle']},
                         {('01.01', '02.01'), ('02.01', '03.01'), ('03.01', '01.02')})
        self.assertEqual(managed(self.root), original)

    def test_cycle_through_numeric_group_gate_is_not_repaired_by_membership(self):
        tracker = world(self.root, [task('01.01'), task('G01.1'), task('02.01')],
                        {'alpha': ['01.01'], 'beta': ['G01.1', '02.01']})
        with self.assertRaises(TaskError) as caught:
            propose_transfer(tracker, fresh(tracker, ['01.01'], 'beta', 1))
        self.assertEqual(caught.exception.details['reason'], 'dependency_cycle')
        self.assertIn('group implementation', {k for e in caught.exception.details['cycle'] for k in e['kinds']})

    def test_whole_result_rejects_duplicate_membership_outside_target_list(self):
        tracker = world(self.root, [task('01.01'), task('01.02'), task('02.01')],
                        {'alpha': ['01.01'], 'beta': ['02.01']})
        sequences = dict(tracker.sequences)
        sequences['beta'] = replace(sequences['beta'], items=('02.01', '01.01'))
        with self.assertRaises(TaskError) as caught:
            analyze_graph(tracker, sequences, ['01.02'])
        self.assertEqual(caught.exception.details['reason'], 'duplicate_membership')
        self.assertEqual(caught.exception.details['task'], '01.01')

    def test_whole_result_rejects_mixed_unit_without_calling_it_a_cycle(self):
        tracker = world(self.root, [task('01.01', unit='pair'), task('01.02', unit='pair')], {'alpha': []})
        staged = copy(tracker)
        staged.tasks = dict(tracker.tasks)
        staged.tasks['01.02'] = replace(tracker.tasks['01.02'],
                                       metadata={**tracker.tasks['01.02'].metadata, 'disposition': 'unplanned'})
        with self.assertRaises(TaskError) as caught:
            analyze_graph(staged, tracker.sequences, ['01.01', '01.02'])
        self.assertEqual(caught.exception.details['reason'], 'mixed_unit')
        self.assertEqual(tracker.tasks['01.02'].disposition, 'planned')

    def test_noncycle_shared_validation_error_is_not_misclassified(self):
        tracker = world(self.root, [task('01.01')], {'alpha': ['01.01'], 'beta': []})
        error = TaskError('An unrelated invalid-data diagnostic', details={'field': 'unit'})
        with mock.patch('queuetie.sequence_transfer_impact._view', side_effect=error):
            with self.assertRaises(TaskError) as caught:
                propose_transfer(tracker, fresh(tracker, ['01.01'], 'beta', 0))
        self.assertIs(caught.exception, error)

    def test_closed_gate_reopening_newly_invalidates_downstream_selection(self):
        tracker = closed_delivery(self.root)
        request, report = self.preview(tracker, ['01.01'], 'beta', 1, reason='Requalify both deliveries')
        required = dict(acknowledge_gates=['G01.1', 'G02.1'], reopen=['04.01', 'G01.1', 'G02.1'],
                        clear_selection=['04.02'], cancel_deferrals=[])
        self.assertEqual(report['required_actions'], required)
        self.assertEqual(report['current_selection']['before'], tracker.state['current'])
        self.assertIsNone(report['current_selection']['after'])
        self.assertEqual(report['current_selection']['new_blockers'], [{'task': '04.01', 'kinds': ['requires']}])
        self.assertEqual(report['current_selection']['before_blockers'], [])
        self.assertEqual(report['completed_impact']['04.01']['path'][0]['prerequisite'], 'G02.1')
        self.assertEqual(report['completed_impact']['04.01']['path'][0]['graph'], 'both')
        self.assertNotIn('01.01', report['completed_impact'])
        request['actions'] = required
        _, consented = transfer_tasks(self.root, request, dry_run=True)
        self.assertTrue(consented['decisions_valid'])
        self.assertTrue(consented['can_apply'])
        original = managed(self.root)
        result, applied = transfer_tasks(self.root, request)
        self.assertEqual(applied['current_selection'], report['current_selection'])
        self.assertIsNone(result.state['current'])
        self.assertEqual(result.done, tracker.done - set(required['reopen']))
        self.assertEqual(result.state['completions'], tracker.state['completions'])
        self.assertEqual(result.state['selections'], tracker.state['selections'])
        self.assertEqual(result.config.done.read_bytes(), original['DONE.md'][0])
        self.assertEqual(result.state['lifecycle'][-1]['tasks'], required['reopen'])
        for gate in ('G01.1', 'G02.1'):
            self.assertEqual(report['gate_effects'][gate]['closure_records'], tracker.state['completions'][gate])
        check_project(Tracker(self.root), generated=True, strict_evidence=True)

    def test_exact_consents_reject_missing_extra_and_duplicate_alias_actions(self):
        tracker = closed_delivery(self.root)
        request, report = self.preview(tracker, ['01.01'], 'beta', 1, reason='Changed context')
        exact = report['required_actions']
        for action in ('acknowledge_gates', 'reopen', 'clear_selection'):
            requested = deepcopy(exact); omitted = requested[action].pop()
            q = dict(request, actions=requested)
            result = propose_transfer(tracker, q)
            self.assertFalse(result['decisions_valid'])
            self.assertEqual(result['missing_actions'][action], [omitted])
        requested = deepcopy(exact); requested['reopen'].append('01.01')
        result = propose_transfer(tracker, dict(request, actions=requested))
        self.assertEqual(result['unexpected_actions']['reopen'], ['01.01'])
        self.assertFalse(result['decisions_valid'])
        edit_task(self.root, 'G01.1', changes={'aliases': ['source-gate']})
        q = dict(request, actions={**exact, 'reopen': ['G01.1', 'source-gate']})
        with self.assertRaises(TaskError) as caught:
            propose_transfer(Tracker(self.root), q)
        self.assertEqual(caught.exception.details['reason'], 'duplicate_action')

    def test_reopen_requires_explicit_rationale_in_both_preview_paths(self):
        tracker = closed_delivery(self.root)
        request = fresh(tracker, ['01.01'], 'beta', 1)
        for call in (lambda: propose_transfer(tracker, request),
                     lambda: transfer_tasks(self.root, request, dry_run=True)):
            with self.assertRaises(TaskError) as caught:
                call()
            self.assertEqual(caught.exception.details['reason'], 'reason_required')
            self.assertIn('G02.1', caught.exception.details['required_actions']['reopen'])

    def test_completion_correction_traverses_removed_old_adjacency(self):
        tracker = world(self.root, [task('01.01', complete=True), task('01.02', complete=True),
                                   task('02.01'), task('03.01', complete=True, requires=['01.02'])],
                        {'alpha': ['01.01', '01.02'], 'beta': ['02.01']})
        _, report = self.preview(tracker, ['01.01'], 'beta', 1, reason='Correct completed prefix')
        self.assertEqual(report['required_actions']['reopen'], ['01.01', '01.02', '03.01'])
        path = report['completed_impact']['01.02']['path']
        self.assertEqual(path, [{'task': '01.02', 'prerequisite': '01.01', 'member': '01.02',
                                 'kinds': ['sequence alpha'], 'graph': 'before'}])
        self.assertEqual(report['completed_prefixes']['beta']['after']['completed'], [])
        self.assertEqual(report['completed_prefixes']['beta']['after']['violations'], [])
        self.assertEqual(tracker.done, {'01.01', '01.02', '03.01'})

    def test_pending_intermediates_transmit_union_impact(self):
        tracker = world(self.root, [task('01.01', complete=True), task('02.01', requires=['01.01']),
                                   task('03.01', complete=True, requires=['02.01']),
                                   task('04.01', complete=True, requires=['03.01'])], {})
        paths = _union_paths(tracker, tracker, {'01.01'})
        self.assertEqual(paths['04.01']['root'], '01.01')
        self.assertEqual([e['task'] for e in paths['04.01']['path']], ['02.01', '03.01', '04.01'])
        self.assertTrue(all(e['graph'] == 'both' for e in paths['04.01']['path']))

    def test_internal_requires_does_not_reopen_unaffected_joint_peer(self):
        tracker = world(self.root, [task('01.01', complete=True, unit='pair'),
                                   task('01.02', complete=True, unit='pair', requires=['01.01'])], {})
        self.assertEqual(set(_union_paths(tracker, tracker, {'01.01'})), {'01.01'})

    def test_joint_peers_inherit_external_reopen_impacts(self):
        tracker = world(self.root, [task('01.01', complete=True), task('02.01'),
                                   task('03.01', unit='pair', complete=True, requires=['01.01']),
                                   task('03.02', unit='pair', complete=True)],
                        {'alpha': ['01.01'], 'beta': ['02.01']})
        _, report = self.preview(tracker, ['01.01'], 'beta', 1, reason='Requalify affected claims')
        self.assertEqual(report['required_actions']['reopen'], ['01.01', '03.01', '03.02'])
        self.assertEqual(report['completed_impact']['03.02']['path'][0]['member'], '03.01')
        self.assertEqual(report['completed_impact']['03.02']['path'][0]['task'], '03.02')

    def test_all_planned_nochange_closed_scope_is_true_noop(self):
        tracker = closed_delivery(self.root)
        request, report = self.preview(tracker, ['01.01'], 'alpha', 0)
        self.assertEqual(report['required_actions'], {k: [] for k in ACTIONS})
        self.assertFalse(report['changed'])
        self.assertTrue(report['can_apply'])
        self.assertTrue(report['gate_effects']['G01.1']['complete_after'])
        self.assertFalse(report['graph_validation']['hypothetical_corrections'])
        original = managed(self.root)
        _, result = transfer_tasks(self.root, request)
        self.assertEqual(result['files'], [])
        self.assertEqual(original, managed(self.root))

    def test_existing_blocker_is_preserved_not_used_as_generic_selection_cleanup(self):
        tracker = world(self.root, [task('01.01'), task('02.01')],
                        {'alpha': ['01.01'], 'beta': ['02.01']}, current='01.01')
        # A retained selection may be blocked after an external catalogue edit.
        # This is not permission for the select command to bypass prerequisites.
        edit_task(self.root, '01.01', changes={'requires': ['02.01']})
        tracker = Tracker(self.root)
        request, report = self.preview(tracker, ['01.01'], 'alpha', 0)
        self.assertEqual(report['required_actions']['clear_selection'], [])
        self.assertEqual(report['current_selection']['before_blockers'], [{'task': '02.01', 'kinds': ['requires']}])
        self.assertEqual(report['current_selection']['before'], report['current_selection']['after'])
        self.assertTrue(report['can_apply'])
        original = managed(self.root)
        transfer_tasks(self.root, request)
        self.assertEqual(managed(self.root), original)

    def test_reorder_requires_changed_closure_but_not_unchanged_final_gate_ack(self):
        tracker = world(self.root, [task('01.01', complete=True), task('01.02', complete=True),
                                   task('G01.1', complete=True), task('G01.2', complete=True)],
                        {'alpha': ['01.01', '01.02', 'G01.1']})
        _, report = self.preview(tracker, ['01.02'], 'alpha', 0, reason='Reordered acceptance')
        self.assertEqual(report['required_actions']['acknowledge_gates'], ['G01.1'])
        self.assertEqual(report['required_actions']['reopen'], ['G01.1', 'G01.2'])
        effect = report['gate_effects']['G01.2']
        self.assertEqual(effect['before']['earlier_gates'], ['G01.1'])
        self.assertEqual(effect['before'], effect['after'])
        self.assertFalse(effect['acknowledge_required'])
        self.assertTrue(effect['reopen_required'])

    def test_gate_obligations_do_not_follow_parent_or_destination_numeric_group(self):
        tracker = world(self.root, [task('01.01', parent='03.01'), task('G01.1'),
                                   task('02.01'), task('G02.1'), task('03.01')],
                        {'alpha': ['01.01'], 'beta': ['02.01']})
        request, report = self.preview(tracker, ['01.01'], 'beta', 0)
        self.assertEqual(report['gates'], {})
        context = report['target_contexts']['01.01']
        self.assertEqual(context['group'], '01')
        self.assertEqual(context['parent'], '03.01')
        self.assertEqual(context['group_gates_before'], ['G01.1'])
        self.assertEqual(context['group_gates_after'], ['G01.1'])
        self.assertEqual(report['gate_effects']['G01.1']['before']['group_members'], ['01.01'])
        result, _ = transfer_tasks(self.root, request)
        self.assertEqual(result.tasks['01.01'].metadata, tracker.tasks['01.01'].metadata)
        self.assertNotIn('01.01', result.edges['G02.1'])
        self.assertIn('01.01', result.edges['G01.1'])

    def test_reports_are_deeply_detached_and_provider_free(self):
        tracker = closed_delivery(self.root)
        before = deepcopy(tracker.state), tracker.catalogue_text, deepcopy(tracker.edges)
        request = dict(fresh(tracker, ['01.01'], 'beta', 1), reason='Inspect only')
        with forbid_providers():
            report = propose_transfer(tracker, request)
        report['current_selection']['before']['reason'] = 'tampered'
        report['gate_effects']['G01.1']['closure_records'].clear()
        report['completed_impact']['04.01']['path'].clear()
        report['target_contexts']['01.01']['group_gates_after'].clear()
        self.assertEqual(before, (tracker.state, tracker.catalogue_text, tracker.edges))
        self.assertEqual(request['targets'], ['01.01'])

    def test_preview_neither_locks_nor_reserves_a_correction_identity(self):
        tracker = closed_delivery(self.root)
        (self.root / '.task-state.lock').unlink()
        request = dict(fresh(tracker, ['01.01'], 'beta', 1), reason='Only a preview')
        original = managed(self.root)
        with mock.patch('queuetie.sequence_transfer_operations.uuid.uuid4', side_effect=AssertionError('reserved identity')):
            _, report = transfer_tasks(self.root, request, dry_run=True)
        self.assertIsNone(report['event'])
        self.assertFalse(report['event_identity_reserved'])
        self.assertFalse((self.root / '.task-state.lock').exists())
        self.assertEqual(managed(self.root), original)
