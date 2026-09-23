"""13.06: exact, detached unit requests and unchanged scheduling/selection."""
from __future__ import annotations
from copy import deepcopy
import itertools
import json
from pathlib import Path
import random
import unittest
from unittest import mock

from hardening_support import sequence, staged
from model_override_contract import unit_summary
from model_units_support import model_definition as definition, scheduling_projection
from planner_reference import reference_plan
from queuetie.errors import TaskError
from queuetie.lifecycle import reopen_task, restore_task
from queuetie.model_units import summarize_model_requests
from queuetie.operations import initialize, add_task, edit_task, done_task, change_state
from queuetie.removal import remove_tasks
from queuetie.tracker import Tracker
from queuetie.validation import check_project
from test_model_inspection import ModelInspectionCase
from test_planner_frontier import waiting_state, wait

A = {'provider': 'codex', 'spec': 'opaque'}
B = {'provider': 'claude', 'spec': 'opaque'}
C = {'provider': 'codex', 'spec': 'opaque '}


class ModelUnitSummaryTests(unittest.TestCase):
    def test_every_short_combination_matches_frozen_independent_contract(self):
        for size in range(1, 5):
            for values in itertools.product((None, A, B, C), repeat=size):
                with self.subTest(values=values):
                    self.assertEqual(summarize_model_requests(values), unit_summary(list(values)))

    def test_empty_list_tuple_and_generator_are_invalid(self):
        for values in ([], (), iter(())):
            with self.assertRaises(TaskError) as error:
                summarize_model_requests(values)
            self.assertEqual(error.exception.code, 'invalid_arguments')

    def test_all_four_states_have_only_uniform_aggregate_pair(self):
        for values, status in (([None, None], 'delegate'), ([A, A], 'uniform'),
                               ([A, None], 'mixed'), ([A, B, None], 'conflict')):
            result = summarize_model_requests(values)
            self.assertEqual(result, {'status': status, 'model_override': A if status == 'uniform' else None})

    def test_single_pass_iterable_and_detached_uniform_result(self):
        values = [deepcopy(A), deepcopy(A)]
        seen = []
        def stream():
            for value in values:
                seen.append(value)
                yield value
        result = summarize_model_requests(stream())
        result['model_override']['spec'] = 'not source'
        self.assertEqual(values, [A, A])
        self.assertEqual(seen, values)

    def test_significant_unicode_whitespace_and_provider_identity(self):
        for left, right in (('a', ' a'), ('a', 'a '), ('a\n', 'a\r\n'),
                            ('café', 'cafe\u0301'), ('x', 'x\t'), ('x', '\ufeffx')):
            with self.subTest(left=left, right=right):
                result = summarize_model_requests([dict(A, spec=left), dict(A, spec=right)])
                self.assertEqual(result['status'], 'conflict')
        self.assertEqual(summarize_model_requests([A, B])['status'], 'conflict')

    def test_equal_interpretations_never_merge_distinct_raw_requests(self):
        # A hypothetical plugin may trim whitespace, but its result is neither
        # needed nor passed to production aggregation.
        descriptions = [{'model': value['spec'].strip()} for value in (A, C)]
        self.assertEqual(descriptions[0], descriptions[1])
        self.assertEqual(summarize_model_requests([A, C])['status'], 'conflict')

    def test_every_accepted_storage_fixture_is_a_valid_single_member_request(self):
        path = Path(__file__).with_name('fixtures')/'model_overrides/cases.json'
        cases = json.loads(path.read_text(encoding='utf-8'))['cases']
        for case in cases:
            if case['accepted']:
                with self.subTest(case=case['id']):
                    self.assertEqual(summarize_model_requests([case['inspection']]), unit_summary([case['inspection']]))


class ModelUnitReportTests(ModelInspectionCase):
    def pair(self, pairs=(A, None), *, done=()):
        return staged(self.root, ''.join(definition(f'01.{index}', value, unit='together',
                      done=index in done, aliases=['first'] if index == 1 else ())
                      for index, value in enumerate(pairs, 1)))

    def test_all_reports_retain_exact_catalogue_order_and_completed_members(self):
        tracker = self.pair((A, B, None), done=(1,))
        expected = {'status': 'conflict', 'model_override': None, 'members': [
            {'task': '01.1', 'complete': True, 'model_override': A},
            {'task': '01.2', 'complete': False, 'model_override': B},
            {'task': '01.3', 'complete': False, 'model_override': None}]}
        self.assertEqual(tracker.unit_model('unit:together'), expected)
        for ident in tracker.tasks:
            self.assertEqual(tracker.status(ident)['unit_model'], expected)
            self.assertEqual(tracker.status(ident, context=True)['unit_model'], expected)
        self.assertEqual(tracker.status('first')['unit_model'], expected)
        self.assertEqual(tracker.next_task()['unit_model'], expected)
        for row in tracker.plan()['forecast'] + tracker.plan()['ready'] + tracker.ready_units():
            self.assertEqual(row['unit_model'], expected)
            self.assertEqual(row['tasks'], ['01.2', '01.3'])

    def test_singleton_gates_and_parentage_do_not_inherit(self):
        text = (definition('01.1', A) + definition('01.1.1', parent='01.1') +
                definition('01.2', B, requires=['01.1']) + definition('G01.1', C) +
                definition('G01.2') + definition('90.1', B))
        tracker = staged(self.root, text, optional_groups=['90'])
        for ident, expected in [('01.1', A), ('01.1.1', None), ('01.2', B),
                                 ('G01.1', C), ('G01.2', None), ('90.1', B)]:
            model = tracker.status(ident)['unit_model']
            self.assertEqual(model['model_override'], expected)
            self.assertEqual(model['status'], 'delegate' if expected is None else 'uniform')
            self.assertEqual([row['task'] for row in model['members']], [ident])
        self.assertFalse(tracker.status('90.1')['enabled'])
        self.assertTrue(tracker.status('G01.1')['blockers'])

    def test_sequences_never_merge_requests_and_gates_keep_their_pair(self):
        text = (definition('01.1', A) + definition('01.2') + definition('G01.1', B) +
                sequence('delivery', ['01.1', '01.2', 'G01.1']))
        tracker = staged(self.root, text)
        result = tracker.sequence_status('delivery')
        self.assertNotIn('unit_model', result)
        self.assertEqual([r['unit_model']['status'] for r in result['members']], ['uniform', 'delegate', 'uniform'])
        self.assertEqual(tracker.status('01.2', context=True)['sequence_context']['gate']['model_override'], B)
        self.assertEqual(scheduling_projection(tracker.plan()), scheduling_projection(reference_plan(tracker)))

    def test_readiness_and_requests_are_orthogonal_for_conflict(self):
        tracker = self.pair((A, B))
        self.assertEqual(tracker.status('01.1')['status'], 'ready')
        self.assertTrue(tracker.status('01.1')['selectable'])
        self.assertEqual(tracker.next_task()['task'], '01.1')
        self.assertEqual(tracker.next_task()['selection_status'], 'ready')
        self.assertEqual(tracker.plan()['queue_status'], 'ready')
        self.assertEqual(tracker.plan()['forecast'][0]['unit_model']['status'], 'conflict')

    def test_completed_unit_stays_inspectable_but_not_recommended(self):
        tracker = self.pair((A, B), done=(1, 2))
        self.assertEqual(tracker.unit_model('unit:together')['status'], 'conflict')
        self.assertEqual(tracker.plan()['forecast'], [])
        self.assertEqual(tracker.ready_units(), [])
        self.assertIsNone(tracker.next_task()['unit_model'])
        self.assertIsNone(tracker.next_task()['task'])

    def test_forecast_hypothetical_completion_never_changes_reported_members(self):
        tracker = staged(self.root, definition('01.1', A) + definition('02.1', A, unit='pair', requires=['01.1']) +
                         definition('02.2', None, unit='pair') + definition('03.1', requires=['02.1', '02.2']))
        result = tracker.plan(3)
        self.assertEqual([r['unit'] for r in result['forecast']], ['01.1', 'unit:pair', '03.1'])
        self.assertFalse(result['forecast'][1]['ready_now'])
        self.assertTrue(all(not m['complete'] for r in result['forecast'] for m in r['unit_model']['members']))
        self.assertEqual(result['forecast'][1]['unit_model']['status'], 'mixed')
        self.assertEqual(tracker.done, set())

    def test_active_and_fallback_reports_use_full_captured_unit(self):
        state = waiting_state()
        state['deferrals']['01.2'] = wait('indefinite')
        text = definition('01.1', A, done=True, unit='pair') + definition('01.2', B, unit='pair')
        tracker = staged(self.root, text, state=state)
        fallback = tracker.plan()['forecast'][0]
        self.assertTrue(fallback['fallback'])
        self.assertEqual(fallback['unit_model']['status'], 'conflict')
        state['current'] = {'task': '01.2', 'reason': 'Retained active choice', 'at_commit': None}
        tracker = staged(self.root, text, state=state)
        plan = tracker.plan()
        self.assertFalse(plan['forecast'][0]['fallback'])
        self.assertEqual(plan['current']['model_override'], B)
        self.assertEqual(plan['current']['unit_model'], fallback['unit_model'])
        self.assertNotIn('unit_model', tracker.state['current'])
        self.assertNotIn('model_override', tracker.active())

    def test_unavailable_invalid_provider_grammar_and_equal_descriptions_are_irrelevant(self):
        tracker = self.pair(({'provider': 'uninstalled', 'spec': '{not provider grammar'}, C, A))
        self.assertEqual(tracker.plan()['forecast'][0]['unit_model']['status'], 'conflict')
        self.assertEqual(tracker.next_task()['selection_status'], 'ready')
        # ModelInspectionCase's import/discovery tripwires cover every call.
        self.assertEqual(tracker.status('first', context=True)['unit_model']['members'][0]['model_override']['provider'], 'uninstalled')

    def test_returned_aggregate_and_all_members_are_independently_detached(self):
        tracker = self.pair((A, A))
        tracker.state['current'] = {'task': '01.1', 'reason': 'Active', 'at_commit': None}
        before = deepcopy((tracker.state, {i:t.metadata for i,t in tracker.tasks.items()}, tracker.units))
        plan = tracker.plan()
        stable = deepcopy(plan)
        report = plan['forecast'][0]['unit_model']
        report['model_override']['spec'] = 'poison aggregate'
        self.assertEqual(report['members'][0]['model_override'], A)
        report['members'][0]['model_override']['provider'] = 'poison member'
        self.assertEqual(report['members'][1]['model_override'], A)
        report['members'].clear()
        self.assertEqual(plan['ready'], stable['ready'])
        self.assertEqual(plan['current'], stable['current'])
        context = tracker.status('first', context=True)
        context['unit_model']['members'][0]['model_override']['spec'] = 'poison context'
        self.assertEqual(context['members'][0]['model_override'], A)
        tracker.next_task()['unit_model']['members'].clear()
        tracker.ready_units()[0]['unit_model']['members'].clear()
        tracker.status('01.1')['unit_model']['model_override'].clear()
        self.assertEqual(tracker.plan(), stable)
        self.assertEqual((tracker.state, {i:t.metadata for i,t in tracker.tasks.items()}, tracker.units), before)

    def test_unknown_and_empty_units_are_not_delegate_reports(self):
        tracker = self.pair()
        with self.assertRaises(TaskError) as error:
            tracker.unit_model('missing')
        self.assertEqual(error.exception.code, 'unknown_identity')
        tracker.units['invalid'] = []
        with self.assertRaises(TaskError):
            tracker.unit_model('invalid')

    def test_inventory_does_not_materialize_aggregate_for_every_row(self):
        tracker = self.pair((A, A, None, B))
        with mock.patch.object(tracker, 'unit_model', side_effect=AssertionError('inventory expanded a unit')):
            rows = tracker.inventory(limit=1, providers=['codex'])['items']
        self.assertEqual(len(rows), 1)
        self.assertNotIn('unit_model', rows[0])
        self.assertEqual(rows[0]['model_override'], A)
        self.assertNotIn('unit_model', tracker.status('01.1', context=True)['members'][0])

    def test_real_completion_reopen_and_membership_edits_recompute_without_cache(self):
        initialize(self.root)
        for ident, pair in [('01.1', A), ('01.2', None)]:
            options = {'model_override': pair} if pair else {}
            add_task(self.root, ident, title=ident, unit='pair', **options)
        old = Tracker(self.root)
        self.assertEqual(old.unit_model('unit:pair')['status'], 'mixed')
        done_task(self.root, '01.1', message='Explicit test evidence only.')
        partial = Tracker(self.root).unit_model('unit:pair')
        self.assertEqual(partial['status'], 'mixed')
        self.assertTrue(partial['members'][0]['complete'])
        edit_task(self.root, '01.2', changes={'model_override': B})
        self.assertEqual(Tracker(self.root).unit_model('unit:pair')['status'], 'conflict')
        edit_task(self.root, '01.2', changes={'unit': None})
        self.assertEqual(Tracker(self.root).unit_model('unit:pair')['status'], 'uniform')
        self.assertEqual(Tracker(self.root).unit_model('01.2')['model_override'], B)
        edit_task(self.root, '01.2', changes={'unit': 'pair', 'model_override': A})
        reopen_task(self.root, '01.1', reason='Check a reopened definition.')
        self.assertEqual(Tracker(self.root).unit_model('unit:pair')['status'], 'uniform')
        self.assertFalse(Tracker(self.root).unit_model('unit:pair')['members'][0]['complete'])
        self.assertEqual(old.unit_model('unit:pair')['status'], 'mixed')
        self.assertFalse(old.unit_model('unit:pair')['members'][0]['complete'])
        check_project(Tracker(self.root), generated=True, strict_evidence=True)

    def test_retired_item_has_no_fabricated_historical_unit_summary(self):
        initialize(self.root)
        add_task(self.root, '01.1', title='Retire', unit='pair', model_override=A)
        add_task(self.root, '01.2', title='Keep', unit='pair', model_override=B)
        remove_tasks(self.root, ['01.1'])
        retired = Tracker(self.root).status('01.1')
        self.assertEqual(retired['model_override'], A)
        self.assertIsNone(retired['unit_model'])
        self.assertEqual(Tracker(self.root).unit_model('unit:pair')['model_override'], B)
        restore_task(self.root, '01.1', reason='Restore exact member request.')
        self.assertEqual(Tracker(self.root).unit_model('unit:pair')['status'], 'conflict')

    def test_reordered_catalogue_controls_member_order_not_task_spelling(self):
        tracker = staged(self.root, definition('01.10', B, unit='pair') + definition('01.2', A, unit='pair'))
        self.assertEqual([r['task'] for r in tracker.unit_model('unit:pair')['members']], ['01.10', '01.2'])
        self.assertEqual(tracker.unit_model('unit:pair')['status'], 'conflict')

    def test_summary_is_read_only_and_does_not_create_files(self):
        tracker = self.pair((A, B))
        before = self.files()
        tracker.plan(); tracker.ready_units(); tracker.status('first'); tracker.status('first', context=True)
        tracker.next_task(); tracker.unit_model('unit:together')
        self.assertEqual(before, self.files())

    def test_annotation_work_is_linear_in_emitted_units_not_forecast_length_squared(self):
        n = 180
        tracker = staged(self.root, ''.join(definition(f'01.{i}', A) for i in range(1, n + 1)))
        with mock.patch.object(tracker, 'unit_model', wraps=tracker.unit_model) as calls:
            tracker.plan(n)
        self.assertEqual(calls.call_count, 2 * n)
        with mock.patch.object(tracker, 'unit_model', wraps=tracker.unit_model) as calls:
            tracker.plan(1)
        self.assertEqual(calls.call_count, n + 1)

    def test_large_context_contains_only_one_aggregate_and_all_members(self):
        tracker = self.pair(tuple(A if i % 2 else None for i in range(120)))
        with mock.patch.object(tracker, 'unit_model', wraps=tracker.unit_model) as calls:
            context = tracker.status('01.1', context=True)
        self.assertEqual(calls.call_count, 1)
        self.assertEqual(len(context['unit_model']['members']), 120)
        self.assertEqual(context['unit_model']['status'], 'mixed')

    def test_seeded_scheduling_deferrals_and_strict_selection_are_unchanged(self):
        def selected(tracker):
            try:
                return scheduling_projection(tracker.next_task())
            except TaskError as error:
                return error.code, str(error), scheduling_projection(error.details)
        for seed in range(24):
            rng = random.Random(seed)
            rows, plain, ids = [], [], []
            state = waiting_state()
            for index in range(10):
                group = '01' if index < 8 else '90'
                members = [f'{group}.{index+1}.{n+1}' for n in range(rng.randint(1, 3))]
                prior = list(ids)
                for ident in members:
                    fields = dict(unit=f'unit-{index}', priority=rng.randrange(6), done=rng.randrange(4)==0,
                                  requires=rng.sample(prior, min(len(prior), rng.randrange(3))))
                    pair = rng.choice((None, A, B, C))
                    rows.append(definition(ident, pair, **fields)); plain.append(definition(ident, **fields))
                    if rng.randrange(2):
                        state['deferrals'][ident] = wait(rng.choice(('date', 'indefinite', 'commits')), rng.choice((5, 25)))
                ids.extend(members)
            for optional in (False, True):
                left = staged(self.root, ''.join(plain), state=deepcopy(state), optional_groups=['90'], include_optional=optional)
                right = staged(self.root, ''.join(rows), state=deepcopy(state), optional_groups=['90'], include_optional=optional)
                unfinished = [i for i in ids if i not in right.done]
                for tracker in (left, right):
                    tracker.head='b'*40; tracker.commit_distances={'a'*40:10}
                    if seed % 2 and unfinished:
                        tracker.state['current'] = {'task': unfinished[-1], 'reason': 'Same selection', 'at_commit': None}
                with self.subTest(seed=seed, optional=optional):
                    before = deepcopy((right.state, right.edges, right.units, right.done))
                    for count in (1, 4, 100):
                        self.assertEqual(scheduling_projection(left.plan(count)), scheduling_projection(right.plan(count)))
                        self.assertEqual(scheduling_projection(right.plan(count)), scheduling_projection(reference_plan(right, count)))
                    self.assertEqual(scheduling_projection(left.ready_units()), scheduling_projection(right.ready_units()))
                    self.assertEqual(selected(left), selected(right))
                    self.assertEqual((right.state, right.edges, right.units, right.done), before)

    def test_cli_human_output_exposes_disagreement_without_eligibility_failure(self):
        initialize(self.root)
        add_task(self.root, '01.1', title='One', unit='pair', model_override=A)
        add_task(self.root, '01.2', title='Two', unit='pair')
        for args in [('status','01.1'), ('status','01.1','--context'), ('plan',), ('plan','--ready'), ('next',)]:
            self.assertIn('mixed', self.invoke(*args, json_mode=False))
        self.assertEqual(self.invoke('plan','--id',json_mode=False), '01.1\n')
        self.assertEqual(self.invoke('next','--id',json_mode=False), '01.1\n')
        selected = self.invoke('select','01.1')
        self.assertEqual(selected['unit_model']['status'], 'mixed')
        self.assertEqual(selected['model_override'], A)
        self.assertNotIn('unit_model', selected['current'])
        cleared = self.invoke('select','--clear')
        self.assertIsNone(cleared['unit_model']); self.assertIsNone(cleared['model_override'])
        self.invoke('check','--generated','--strict-evidence')

    def test_equivalent_json_escapes_are_uniform_in_production_parser(self):
        pair = dict(A, spec='café')
        text = definition('01.1', pair, unit='pair') + definition('01.2', pair, unit='pair')
        # One literal source spelling, one ASCII JSON escape; decoded strings agree.
        text = text.replace(r'\u00e9', 'é', 1)
        tracker = staged(self.root, text)
        self.assertEqual(tracker.unit_model('unit:pair')['model_override'], pair)
        self.assertEqual(tracker.unit_model('unit:pair')['status'], 'uniform')

    def test_active_excluded_unit_is_reported_without_becoming_recommended(self):
        state = waiting_state()
        state['current'] = {'task': '90.1', 'reason': 'Retained after policy change', 'at_commit': None}
        tracker = staged(self.root, definition('90.1', A, unit='pair') + definition('90.2', B, unit='pair'),
                         state=state, optional_groups=['90'])
        plan = tracker.plan()
        self.assertEqual(plan['forecast'], [])
        self.assertEqual(plan['current']['unit_model']['status'], 'conflict')
        self.assertIsNone(tracker.next_task()['unit_model'])
        self.assertEqual(scheduling_projection(plan), scheduling_projection(reference_plan(tracker)))

    def test_model_reports_never_bypass_existing_gate_and_ordering_rules(self):
        invalid = [definition('01.1', A, unit='pair') + definition('G01.1', A, unit='pair'),
                   definition('01.1', A, unit='pair') + definition('01.2', A, unit='pair', after=['01.1']),
                   definition('01.1', A, unit='pair') + definition('01.2', A, unit='pair') +
                   sequence('ordered', ['01.1', '01.2'])]
        for text in invalid:
            with self.subTest(text=text), self.assertRaises(TaskError):
                staged(self.root, text)

    def test_filters_and_later_inclusion_do_not_change_full_unit_request(self):
        tracker = staged(self.root, definition('90.1', A, unit='pair') + definition('90.2', None, unit='pair'),
                         optional_groups=['90'])
        original = tracker.unit_model('unit:pair')
        self.assertEqual(len(tracker.inventory(providers=['codex'], limit=1)['items']), 1)
        self.assertEqual(tracker.unit_model('unit:pair'), original)
        tracker.include_optional = True
        self.assertEqual(tracker.plan()['forecast'][0]['unit_model'], original)
        self.assertEqual(original['status'], 'mixed')

    def test_human_and_markdown_summary_escape_untrusted_specification(self):
        spec = '\x1b[31m\x85\u202e<script>[x](y)` café ' + 'a'*200
        pair = dict(A, spec=spec)
        initialize(self.root)
        add_task(self.root,'01.1',title='One',unit='pair',model_override=pair)
        add_task(self.root,'01.2',title='Two',unit='pair',model_override=pair)
        for args in [('status','01.1'), ('plan',), ('plan','--ready'), ('next',)]:
            text = self.invoke(*args, json_mode=False)
            self.assertNotIn('\x1b',text); self.assertNotIn('\x85',text); self.assertNotIn('\u202e',text)
            self.assertIn('uniform',text); self.assertIn('truncated',text)
        markdown = (self.root/'TODO.md').read_text()
        self.assertIn('unit model:',markdown)
        self.assertNotIn('<script>',markdown)
        self.assertEqual(self.invoke('plan')['forecast'][0]['unit_model']['model_override'],pair)


if __name__ == '__main__':
    unittest.main()
