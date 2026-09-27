"""25.01 executable design witnesses; no production transfer implementation."""
from __future__ import annotations

import ast
from copy import deepcopy
import json
from pathlib import Path
import unittest
from unittest import mock

import sequence_transfer_contract as transfer


ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / 'tests/fixtures/sequence_transfers'
CONTRACT = json.loads((FIXTURES / 'contract.json').read_text())
CORPUS = json.loads((FIXTURES / 'transfers.json').read_text())
CASES = CORPUS['cases']


def actions(value):
    return {name: sorted(value.get(name, [])) for name in CONTRACT['actions']}


def fixture_case(self, case):
    world = deepcopy(CORPUS['worlds'][case['world']])
    request = deepcopy(case['request'])
    before, original_request = deepcopy(world), deepcopy(request)
    expected = case['expected']
    if not expected['accepted']:
        for operation in (transfer.propose, transfer.apply_witness):
            with self.assertRaises(transfer.ContractError) as caught:
                operation(world, request)
            self.assertEqual(caught.exception.reason, expected['reason'])
            self.assertEqual(caught.exception.code, CONTRACT['errors'][expected['reason']])
            for key, value in expected.get('details', {}).items():
                self.assertEqual(caught.exception.details[key], value)
    else:
        proposal = transfer.propose(world, request)
        self.assertEqual(proposal['can_apply'], expected['can_apply'])
        self.assertEqual(proposal['changed'], expected['changed'])
        self.assertFalse(proposal['completion_evidence'])
        self.assertIsNone(proposal['event'])
        self.assertFalse(proposal['already_applied'])
        required = actions(expected.get('required_actions', {}))
        self.assertEqual(proposal['required_actions'], required)
        # Source/target/action aliases have already been independently tested by
        # explicit fixtures; compare the whole normalized consent calculation.
        requested = proposal['request']['actions']
        missing = {name: sorted(set(required[name]) - set(requested[name])) for name in CONTRACT['actions']}
        extra = {name: sorted(set(requested[name]) - set(required[name])) for name in CONTRACT['actions']}
        self.assertEqual(proposal['missing_actions'], missing)
        self.assertEqual(proposal['unexpected_actions'], extra)
        if 'unexpected_actions' in expected:
            self.assertEqual(extra, actions(expected['unexpected_actions']))
        if not proposal['can_apply']:
            # Applying consumes this same complete proposal; it cannot switch
            # to a second, more permissive acceptance path or partial batch.
            with mock.patch.object(transfer, 'propose', return_value=deepcopy(proposal)) as proposed:
                with self.assertRaises(transfer.ContractError) as caught:
                    transfer.apply_witness(world, request)
            proposed.assert_called_once_with(world, request)
            self.assertEqual(caught.exception.reason, 'reconciliation_required')
            self.assertEqual(caught.exception.code, 'conflict')
            self.assertEqual(caught.exception.details['required'], required)
            self.assertEqual(caught.exception.details['missing'], missing)
            self.assertEqual(caught.exception.details['unexpected'], extra)
        else:
            with mock.patch.object(transfer, 'propose', return_value=deepcopy(proposal)) as proposed:
                applied = transfer.apply_witness(world, request)
            proposed.assert_called_once_with(world, request)
            after = applied['world']
            transfer.validate_world(after)
            self.assertIsNot(after, world)
            for name in ('sequences', 'memberships', 'gates', 'planning_changes', 'target_contexts',
                         'dependency_changes', 'required_actions', 'action_context', 'correction_reason',
                         'changed_targets', 'unchanged_targets'):
                self.assertEqual(applied[name], proposal[name], name)
            if 'sequences' in expected:
                self.assertEqual(after['sequences'], expected['sequences'])
            if 'targets' in expected:
                self.assertEqual(proposal['request']['targets'], expected['targets'])
            if 'gates' in expected:
                self.assertEqual(sorted(proposal['gates']), expected['gates'])
            old_tasks = {task['id']: task for task in world['tasks']}
            new_tasks = {task['id']: task for task in after['tasks']}
            self.assertEqual(list(new_tasks), list(old_tasks))
            for ident, old in old_tasks.items():
                new = new_tasks[ident]
                for field in set(old) | set(new):
                    if field not in {'disposition', 'complete', 'cycle'}:
                        self.assertEqual(new.get(field), old.get(field), (ident, field))
                if old.get('complete') != new.get('complete'):
                    self.assertIn(ident, required['reopen'])
                    self.assertFalse(new['complete'])
                if transfer.planning.disposition(old) != transfer.planning.disposition(new):
                    self.assertIn(ident, proposal['request']['planning']['targets'])
            for field in ('completion_journal', 'completion_history', 'notes', 'selection_history', 'deferral_history'):
                self.assertEqual(after.get(field), world.get(field), field)
            self.assertEqual(after.get('planning_events', [])[:len(world.get('planning_events', []))], world.get('planning_events', []))
            self.assertEqual(after.get('transfer_events', [])[:len(world.get('transfer_events', []))], world.get('transfer_events', []))
            self.assertEqual(set(after['sequences']), set(world['sequences']))
            members = [ident for items in after['sequences'].values() for ident in items]
            self.assertEqual(len(members), len(set(members)))
            self.assertLessEqual(set(members), set(new_tasks))
            for name, items in after['sequences'].items():
                retained_before = [i for i in world['sequences'][name] if i not in proposal['request']['targets']]
                retained_after = [i for i in items if i not in proposal['request']['targets']]
                self.assertEqual(retained_after, retained_before)
            for ident, value in expected.get('dispositions', {}).items():
                self.assertEqual(transfer.planning.disposition(new_tasks[ident]), value)
            for ident, value in expected.get('complete', {}).items():
                self.assertEqual(new_tasks[ident]['complete'], value)
            for ident, value in expected.get('parent', {}).items():
                self.assertEqual(new_tasks[ident]['parent'], value)
            graph = transfer._graph(after)
            for ident, prerequisites in expected.get('retained_group_prerequisites', {}).items():
                self.assertEqual(sorted(graph[ident]), sorted(prerequisites))
            for field in ('current', 'deferrals'):
                if field in expected:
                    self.assertEqual(after[field], expected[field])
            for ident, task in new_tasks.items():
                if transfer.planning.disposition(task) != 'planned' and not task.get('removed'):
                    self.assertNotIn(ident, members)
                    self.assertNotIn(ident, after['deferrals'])
                    self.assertNotEqual(ident, after['current'])
                    self.assertFalse(task['complete'])
            if applied['changed']:
                self.assertEqual(len(after['transfer_events']), len(world['transfer_events']) + 1)
                self.assertFalse(applied['event']['completion_evidence'])
                self.assertNotIn('recorded_at', applied['event'])
                self.assertNotIn('operation_id', applied['event'])
                self.assertEqual(applied['event']['request'], proposal['request'])
                applied['event']['request']['targets'].append('caller mutation')
                self.assertNotEqual(applied['event'], after['transfer_events'][-1])
            else:
                self.assertEqual(after, world)
                self.assertIsNone(applied['event'])
        # Even a blocked preview is a detached complete value, not mutable input.
        proposal['world']['tasks'][0]['model_override']['spec'] = 'caller mutation'
        proposal['request']['targets'].append('caller mutation')
        proposal['memberships'].clear()
    self.assertEqual(world, before)
    self.assertEqual(request, original_request)


class TransferFixtures(unittest.TestCase):
    pass


def bind(case):
    def test(self):
        fixture_case(self, case)
    test.__name__ = 'test_' + case['id']
    test.__doc__ = 'Frozen independently expected sequence transfer: ' + case['id']
    setattr(TransferFixtures, test.__name__, test)


for case in CASES:
    bind(case)


class TransferContractInvariants(unittest.TestCase):
    def case(self, name):
        row = next(row for row in CASES if row['id'] == name)
        return deepcopy(CORPUS['worlds'][row['world']]), deepcopy(row['request'])

    def refusal(self, world, request, reason):
        before, original_request = deepcopy(world), deepcopy(request)
        with self.assertRaises(transfer.ContractError) as caught:
            transfer.apply_witness(world, request)
        self.assertEqual((caught.exception.reason, caught.exception.code), (reason, CONTRACT['errors'][reason]))
        self.assertEqual(world, before)
        self.assertEqual(request, original_request)

    def test_fixed_vocabulary_and_unique_frozen_ids(self):
        self.assertEqual(CONTRACT['schema_version'], 1)
        self.assertEqual(CORPUS['schema_version'], 1)
        self.assertEqual(CONTRACT['task'], '25.01')
        self.assertEqual(CORPUS['task'], '25.01')
        self.assertEqual(CONTRACT['errors'], transfer.ERROR_CODES)
        self.assertEqual(CONTRACT['actions'], list(transfer.ACTION_NAMES))
        self.assertEqual(len(CASES), 111)
        self.assertEqual(len(CASES), len({row['id'] for row in CASES}))
        self.assertEqual(len(CORPUS['worlds']), 27)

    def test_required_domains_have_positive_and_negative_witnesses(self):
        for tag in ('move', 'attach', 'detach', 'reorder', 'batch', 'aliases', 'empty', 'identity',
                    'gates', 'closed', 'completed', 'units', 'planning', 'selection', 'holds', 'optional'):
            rows = [row for row in CASES if tag in row['tags']]
            self.assertTrue(any(row['expected'].get('can_apply') is True for row in rows), tag)
            self.assertTrue(any(not row['expected'].get('can_apply', False) for row in rows), tag)

    def test_pure_oracle_has_no_io_provider_clock_or_runtime_import(self):
        source = Path(transfer.__file__).read_text()
        tree = ast.parse(source)
        modules = [node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)]
        modules += [alias.name for node in ast.walk(tree) if isinstance(node, ast.Import) for alias in node.names]
        self.assertFalse(any(name and name.startswith(('queuetie', 'subprocess', 'datetime', 'uuid')) for name in modules))
        world, request = self.case('move_between_sequences')
        with mock.patch('builtins.open', side_effect=AssertionError('oracle I/O')):
            proposal = transfer.propose(world, request)
            applied = transfer.apply_witness(world, request)
        self.assertTrue(proposal['can_apply'] and applied['changed'])

    def test_keyed_original_request_replays_without_new_evidence(self):
        world, request = self.case('closed_source_destination_exact_reopen')
        request['request_id'] = 'exact-transfer'
        first = transfer.apply_witness(world, request)
        request['expected_revision'] = 'r0'  # Exact retained receipt precedes a stale review token.
        again = transfer.apply_witness(first['world'], request)
        self.assertTrue(again['already_applied'])
        self.assertFalse(again['changed'])
        self.assertEqual(again['world'], first['world'])
        self.assertEqual(again['replayed_event'], first['event'])
        self.assertIsNone(again['event'])

    def test_unkeyed_old_source_stays_stale_despite_matching_final_placement(self):
        world, request = self.case('move_between_sequences')
        first = transfer.apply_witness(world, request)
        self.refusal(first['world'], request, 'stale_source')
        request['source'] = {'01.01': {'sequence': 'beta', 'position': 1}}
        fresh = transfer.apply_witness(first['world'], request)
        self.assertFalse(fresh['changed'])
        self.assertEqual(fresh['world'], first['world'])

    def test_matching_destination_without_retained_receipt_is_not_replay(self):
        world, request = self.case('move_between_sequences')
        request['request_id'] = 'receipt-required'
        first = transfer.apply_witness(world, request)['world']
        first['transfer_events'].clear()
        self.refusal(first, request, 'stale_source')

    def test_action_set_order_and_aliases_normalize_for_exact_retry(self):
        world, request = self.case('closed_source_destination_exact_reopen')
        request['request_id'] = 'consent-set'
        first = transfer.apply_witness(world, request)
        for values in request['actions'].values():
            values.reverse()
        again = transfer.apply_witness(first['world'], request)
        self.assertTrue(again['already_applied'])
        self.assertEqual(again['replayed_event'], first['event'])

    def test_target_order_is_not_normalized_for_retry(self):
        world, request = self.case('ordered_batch_retains_request_order')
        request['request_id'] = 'ordered-block'
        first = transfer.apply_witness(world, request)['world']
        request['targets'].reverse()
        self.refusal(first, request, 'request_id_conflict')

    def test_changed_request_reason_conflicts_with_reserved_identity(self):
        world, request = self.case('move_between_sequences')
        request.update(request_id='request-reason', reason='Original decision.')
        first = transfer.apply_witness(world, request)['world']
        request['reason'] = 'A different decision.'
        self.refusal(first, request, 'request_id_conflict')

    def test_retry_binds_placement_cycles_current_holds_and_gate_context(self):
        world, request = self.case('move_between_sequences')
        request['request_id'] = 'postconditions'
        first = transfer.apply_witness(world, request)['world']
        variants = []
        changed = deepcopy(first); changed['tasks'][0]['cycle'] = 1; variants.append(changed)
        changed = deepcopy(first); changed['deferrals']['01.01'] = {'mode': 'indefinite', 'reason': 'New hold'}; variants.append(changed)
        changed = deepcopy(first); changed['sequences']['beta'].append('03.01'); variants.append(changed)
        for changed in variants:
            with self.subTest(change=variants.index(changed)):
                self.refusal(changed, request, 'stale_retry')

    def test_retry_binds_exact_addressed_planning_history_not_only_count(self):
        world, request = self.case('explicit_planning_attaches_review')
        request['request_id'] = 'retained-rationale'
        first = transfer.apply_witness(world, request)['world']
        first['planning_events'][0]['reason'] = 'Changed retained evidence without a new row.'
        self.refusal(first, request, 'stale_retry')

    def test_retry_binds_exact_addressed_selection_and_deferral_history(self):
        for category, field in (('plain_move_preserves_expired_hold', 'deferral_history'),
                                ('moving_before_selected_named_clear', 'selection_history')):
            world, request = self.case(category)
            request['request_id'] = 'retained-history'
            first = transfer.apply_witness(world, request)['world']
            first[field][0]['reason'] = 'Changed retained row without changing its count.'
            self.refusal(first, request, 'stale_retry')

    def test_retry_retains_independent_notes_and_definition_text(self):
        world, request = self.case('move_between_sequences')
        request['request_id'] = 'independent-progress'
        first = transfer.apply_witness(world, request)['world']
        first['notes'].append({'task': '03.01', 'message': 'Independent progress.'})
        first['tasks'][0]['title'] = 'A clarified title with identical membership meaning'
        first['revision'] = 'r2'
        again = transfer.apply_witness(first, request)
        self.assertTrue(again['already_applied'])
        self.assertEqual(again['world'], first)

    def test_noop_does_not_reserve_key_or_allocate_receipt(self):
        world, request = self.case('current_binding_same_position_noop')
        noop = transfer.apply_witness(world, request)
        self.assertEqual(noop['world'], world)
        request.update(destination='beta', position=0)
        applied = transfer.apply_witness(noop['world'], request)
        self.assertTrue(applied['changed'])
        self.assertEqual(len(applied['world']['transfer_events']), 1)

    def test_companion_reason_can_supply_explicit_reopen_rationale(self):
        world = deepcopy(CORPUS['worlds']['closed'])
        request = dict(targets=['01.01'], source={'01.01': {'sequence': 'alpha', 'position': 0}},
                       destination=None, position=None,
                       planning={'targets': ['01.01'], 'disposition': 'unplanned', 'reason': 'Withdraw and correct this scope.'},
                       actions={'acknowledge_gates': ['G01.1'], 'reopen': ['01.01', 'G01.1']})
        applied = transfer.apply_witness(world, request)
        self.assertEqual(applied['correction_reason'], 'Withdraw and correct this scope.')
        self.assertEqual(applied['event']['correction_reason'], applied['correction_reason'])
        self.assertEqual(applied['world']['completion_history'], world['completion_history'])

    def test_gate_group_scope_and_ordered_closing_scope_remain_distinct(self):
        world, request = self.case('numeric_group_and_parent_never_transfer')
        result = transfer.propose(world, request)
        source = result['gates']['G01.1']
        self.assertEqual(source['before']['group_members'], ['01.01', '01.02'])
        self.assertEqual(source['after']['group_members'], ['01.01', '01.02'])
        self.assertEqual(source['before']['closing_sequences'], {'alpha': ['01.01']})
        self.assertEqual(source['after']['closing_sequences'], {'alpha': []})
        self.assertNotIn('G01.2', result['gates'])
        context = result['target_contexts']['01.01']
        self.assertEqual((context['group'], context['parent']), ('01', '03.01'))
        self.assertEqual(context['requires'], [])
        self.assertEqual(context['new_effective'], ['02.01'])

    def test_incomplete_preview_is_complete_detached_and_abandonable(self):
        world, request = self.case('closed_acknowledgement_is_not_reopening')
        before = deepcopy(world)
        result = transfer.propose(world, request)
        self.assertFalse(result['can_apply'])
        self.assertEqual(result['sequences'], {'alpha': {'before': ['01.01', 'G01.1'], 'after': ['G01.1']},
                                               'beta': {'before': ['02.01', 'G02.1'], 'after': ['02.01', '01.01', 'G02.1']}})
        self.assertEqual(result['missing_actions']['reopen'], ['G01.1', 'G02.1'])
        self.assertEqual(result['world']['transfer_events'], world['transfer_events'])
        result['world']['tasks'].clear()
        result['gates']['G01.1']['before']['group_members'].clear()
        self.assertEqual(world, before)

    def test_changed_and_unchanged_batch_participants_are_explicit(self):
        world = deepcopy(CORPUS['worlds']['basic'])
        request = dict(targets=['01.01', '01.02'], source={'01.01': {'sequence': 'alpha', 'position': 0},
                       '01.02': {'sequence': 'alpha', 'position': 1}}, destination='alpha', position=0)
        noop = transfer.propose(world, request)
        self.assertEqual(noop['changed_targets'], [])
        self.assertEqual(noop['unchanged_targets'], ['01.01', '01.02'])
        self.assertFalse(noop['changed'])
        request['targets'].reverse()
        changed = transfer.propose(world, request)
        self.assertEqual(changed['changed_targets'], ['01.02', '01.01'])
        self.assertEqual(changed['unchanged_targets'], [])


if __name__ == '__main__':
    unittest.main()
