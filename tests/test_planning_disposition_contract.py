"""24.01: executable design witnesses; no new runtime planning feature is claimed."""
from __future__ import annotations
import copy
import json
from pathlib import Path
import unittest

from planning_disposition_contract import (
    ContractError, ERROR_CODES, VALUES, canonical_metadata, decode, disposition,
    graph, projection, propose, safe_reason, validate, authoring_syntax, overview,
)

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT/'tests/fixtures/planning_dispositions'
TRANSITIONS = json.loads((FIXTURES/'transitions.json').read_text())['cases']
STORAGE = json.loads((FIXTURES/'storage.json').read_text())['cases']
REPORTS = json.loads((FIXTURES/'reports.json').read_text())['cases']


def transition_case(self, case):
    world, request = copy.deepcopy(case['world']), copy.deepcopy(case['request'])
    before, before_request = copy.deepcopy(world), copy.deepcopy(request)
    expected = case['expected']
    if not expected['accepted']:
        with self.assertRaises(ContractError) as caught:
            propose(world, request)
        self.assertEqual(caught.exception.reason, expected['reason'])
        self.assertEqual(caught.exception.code, ERROR_CODES[expected['reason']])
        for key, value in expected.get('details', {}).items():
            self.assertEqual(caught.exception.details.get(key), value)
    else:
        result = propose(world, request)
        self.assertEqual(result['changed'], expected['changed'])
        after = result['world']
        validate(after)
        self.assertIsNot(after, world)
        for field in ('completion_journal', 'notes', 'selection_history', 'deferral_history'):
            self.assertEqual(after.get(field), world.get(field), field)
        self.assertEqual(after.get('planning_events', [])[:len(world.get('planning_events', []))], world.get('planning_events', []))
        old_tasks, new_tasks = ({t['id']:t for t in w['tasks']} for w in (world, after))
        self.assertTrue(set(old_tasks) <= set(new_tasks))
        for ident, old in old_tasks.items():
            for field in set(old) | set(new_tasks[ident]):
                if field not in {'disposition', 'complete', 'cycle'}:
                    self.assertEqual(new_tasks[ident].get(field), old.get(field), (ident, field))
            if old['complete'] != new_tasks[ident]['complete']:
                self.assertIn(ident, request.get('actions', {}).get('reopen', []))
                self.assertFalse(new_tasks[ident]['complete'])
        if not result['changed']:
            self.assertEqual(world, after)
            self.assertIsNone(result['event'])
        else:
            self.assertEqual(len(after['planning_events']), len(world.get('planning_events', []))+1)
            self.assertIs(result['event']['completion_evidence'], False)
            self.assertEqual(result['event']['targets'], request['targets'])
            if 'event_kind' in expected:
                self.assertEqual(result['event']['kind'], expected['event_kind'])
            if 'reason' in expected:
                self.assertEqual(result['event']['reason'], expected['reason'])
        for ident, d in expected.get('dispositions', {}).items():
            self.assertEqual(disposition(new_tasks[ident]), d)
        for ident in expected.get('pending', []):
            self.assertFalse(new_tasks[ident]['complete'])
        for ident, cycle in expected.get('cycles', {}).items():
            self.assertEqual(new_tasks[ident].get('cycle'), cycle)
        for field in ('current', 'deferrals', 'sequences'):
            if field in expected:
                self.assertEqual(after[field], expected[field])
        p = projection(after, include_optional=True)
        offplan = set(p['review'] + p['rejected'])
        self.assertFalse(offplan & set(p['implementation_candidates']))
        for members in p['effective_gate_members'].values():
            self.assertFalse(offplan & set(members))
        # Consumers may mutate the detached result without touching inputs.
        if after['tasks']:
            after['tasks'][0]['title'] = 'consumer mutation'
        if result['event'] is not None:
            result['event']['targets'].append('consumer mutation')
            self.assertNotEqual(result['event'], after['planning_events'][-1])
    self.assertEqual(world, before)
    self.assertEqual(request, before_request)


class TransitionFixtures(unittest.TestCase):
    pass


def storage_case(self, case):
    if 'error' in case:
        with self.assertRaises(ContractError) as caught:
            canonical_metadata(decode(case['raw']))
        self.assertEqual(caught.exception.reason, case['error'])
    else:
        metadata = decode(case['raw'])
        before = copy.deepcopy(metadata)
        actual = canonical_metadata(metadata)
        self.assertEqual(actual, case['expected'])
        self.assertEqual(canonical_metadata(decode(json.dumps(actual))), actual)
        self.assertEqual(disposition(metadata), disposition(actual))
        self.assertEqual(metadata, before)
        self.assertIsNot(actual, metadata)


class StorageFixtures(unittest.TestCase):
    pass


def report_case(self, case):
    before = copy.deepcopy(case['world'])
    result = projection(case['world'])
    for key, value in case['expected'].items():
        self.assertEqual(result[key], value, key)
    self.assertEqual(case['world'], before)
    self.assertFalse(set(result['review']) & set(result['rejected']))
    for include_optional in (False, True):
        included = projection(case['world'], include_optional=include_optional)
        self.assertFalse(set(included['implementation_candidates']) & set(included['review'] + included['rejected']))
    empty = result['empty_recommendation']
    if empty is not None:
        for verb in ('next', 'plan'):
            self.assertEqual(empty[verb+'_id_stdout'], 'no_task\n')
            self.assertEqual(empty[verb+'_id_stderr'], '')
            self.assertEqual(empty[verb+'_id_exit'], 0)
        self.assertEqual(empty['selection_status'], 'no-planned-work')
        self.assertIsNone(empty['task'])
        self.assertEqual(empty['review_count'], len(result['review']))
        self.assertEqual(empty['rejected_count'], len(result['rejected']))
    if result['review']:
        result['review'].clear()
        self.assertEqual(case['world'], before)


class ReportingFixtures(unittest.TestCase):
    pass


def bind(cls, case, runner):
    def test(self):
        runner(self, case)
    test.__name__ = 'test_' + case['id']
    test.__doc__ = 'Frozen ' + case['id'] + ' contract witness.'
    setattr(cls, test.__name__, test)


for case in TRANSITIONS:
    bind(TransitionFixtures, case, transition_case)
for case in STORAGE:
    bind(StorageFixtures, case, storage_case)
for case in REPORTS:
    bind(ReportingFixtures, case, report_case)


class SyntaxFixtures(unittest.TestCase):
    pass


def syntax_case(self, case):
    before=copy.deepcopy(case['argv'])
    if 'error' in case:
        with self.assertRaises(ContractError) as caught:
            authoring_syntax(case['argv'])
        self.assertEqual(caught.exception.reason,case['error'])
    else:
        result=authoring_syntax(case['argv'])
        self.assertEqual(result['to'],case['to'])
        self.assertTrue(result['advisory_plan_unchanged'])
    self.assertEqual(case['argv'],before)


for case in json.loads((FIXTURES/'cli.json').read_text())['cases']:
    bind(SyntaxFixtures,case,syntax_case)


class ContractInvariants(unittest.TestCase):
    def case(self, ident):
        return copy.deepcopy(next(c for c in TRANSITIONS if c['id'] == ident))

    def test_all_six_transitions_are_independently_expected(self):
        expected = {(a,b) for a in VALUES for b in VALUES if a != b}
        found = set()
        for c in TRANSITIONS:
            if c['expected']['accepted'] and c['tags'] == ['directions']:
                found.add((disposition(c['world']['tasks'][0]), c['request']['to']))
        self.assertEqual(found, expected)

    def test_mandatory_categories_have_positive_and_negative_witnesses(self):
        for tag in ('directions','creation','gates','completed','selection','deferral',
                    'units','dependencies','sequences','closed','reasons','identity'):
            cases = [c for c in TRANSITIONS if tag in c['tags']]
            self.assertTrue(any(c['expected']['accepted'] for c in cases),tag)
            self.assertTrue(any(not c['expected']['accepted'] for c in cases),tag)

    def test_fixture_names_unique_and_contract_versions_exact(self):
        for name in ('transitions', 'storage', 'reports', 'cli'):
            data = json.loads((FIXTURES/(name+'.json')).read_text())
            self.assertEqual(data['schema_version'],1)
            self.assertEqual(data['task'],'24.01')
            ids=[c['id'] for c in data['cases']]
            self.assertEqual(len(ids),len(set(ids)))
            self.assertTrue(ids)

    def test_exact_event_retry_is_noop_even_with_original_actions(self):
        c=self.case('closed_sequence_complete_reopen')
        result=propose(c['world'],c['request'])
        request=dict(c['request'],retry_event=result['event']['ordinal'])
        again=propose(result['world'],request)
        self.assertFalse(again['changed'])
        self.assertEqual(again['world'],result['world'])
        self.assertEqual(again['replayed_event'],result['event'])

    def test_retry_after_intervening_reconsideration_is_stale(self):
        c=self.case('planned_to_rejected')
        first=propose(c['world'],c['request'])
        second=propose(first['world'],dict(targets=['01.01'],to='unplanned',reason='Reconsider'))
        with self.assertRaises(ContractError) as caught:
            propose(second['world'],dict(c['request'],retry_event=first['event']['ordinal']))
        self.assertEqual(caught.exception.reason,'stale_retry')

    def test_retry_changed_reason_is_not_equivalent(self):
        c=self.case('planned_to_rejected')
        first=propose(c['world'],c['request'])
        with self.assertRaises(ContractError) as caught:
            propose(first['world'],dict(c['request'],reason='different',retry_event=first['event']['ordinal']))
        self.assertEqual(caught.exception.reason,'stale_retry')

    def test_retry_does_not_reuse_old_completion_cycle(self):
        c=self.case('rejected_to_planned')
        first=propose(c['world'],c['request'])
        first['world']['tasks'][0]['cycle']=1
        with self.assertRaises(ContractError) as caught:
            propose(first['world'],dict(c['request'],retry_event=first['event']['ordinal']))
        self.assertEqual(caught.exception.reason,'stale_retry')

    def test_retry_cannot_restore_new_selection_or_hold(self):
        c=self.case('unplanned_to_planned')
        for mutate in (lambda w:w.update(current='01.01'),
                       lambda w:w.update(deferrals={'01.01':{'mode':'indefinite'}})):
            first=propose(c['world'],c['request']);mutate(first['world'])
            with self.assertRaises(ContractError) as caught:
                propose(first['world'],dict(c['request'],retry_event=first['event']['ordinal']))
            self.assertEqual(caught.exception.reason,'stale_retry')

    def test_repeated_rejection_keeps_earlier_reasons(self):
        c=self.case('planned_to_rejected')
        first=propose(c['world'],c['request'])
        second=propose(first['world'],dict(targets=['01.01'],to='unplanned',reason='Review anew'))
        third=propose(second['world'],dict(targets=['01.01'],to='rejected',reason='New rejection'))
        events=third['world']['planning_events']
        self.assertEqual([e['reason'] for e in events],['Explicit decision','Review anew','New rejection'])
        self.assertTrue(all(e['completion_evidence'] is False for e in events))
        self.assertEqual(third['world']['completion_journal'],c['world']['completion_journal'])

    def test_reentry_does_not_restore_prior_selection_hold_or_membership(self):
        c=self.case('sequence_middle_detach')
        c['world']['current']='01.02';c['world']['deferrals']={'01.02':{'mode':'date','until':'2000-01-01'}}
        c['request']['actions'].update(clear_selection=['01.02'],cancel_deferrals=['01.02'])
        off=propose(c['world'],c['request'])
        back=propose(off['world'],dict(targets=['01.02'],to='planned',reason='Fresh commitment',placement={'01.02':'group-only'}))
        self.assertIsNone(back['world']['current'])
        self.assertEqual(back['world']['deferrals'],{})
        self.assertEqual(back['world']['sequences'],{'delivery':['01.01','01.03']})

    def test_withdrawal_connects_remaining_sequence_neighbors(self):
        c=self.case('sequence_middle_detach')
        after=propose(c['world'],c['request'])['world']
        self.assertEqual(graph(after)['01.03'],{'01.01'})
        self.assertNotIn('01.02',graph(after))

    def test_final_group_gate_still_depends_on_prior_gates(self):
        c=self.case('withdraw_last_member_does_not_complete_gate')
        c['world']['tasks'].append(dict(id='G01.2',complete=False))
        c['request']['actions']['acknowledge_gates'].append('G01.2')
        after=propose(c['world'],c['request'])['world']
        self.assertEqual(graph(after)['G01.2'],{'G01.1'})

    def test_archived_value_is_not_reprojected_from_live_state(self):
        old={'disposition':'rejected'}
        current={'disposition':'planned'}
        self.assertEqual(disposition(old),'rejected')
        self.assertEqual(disposition(current),'planned')
        self.assertEqual(disposition({}),'planned')

    def test_safe_human_reason_and_reversible_json(self):
        value='reason\x1b[31m\n\r\t\u202eRTL → 保留'
        rendered=safe_reason(value)
        self.assertNotIn('\x1b',rendered)
        self.assertNotIn('\u202e',rendered)
        self.assertNotIn('\n',rendered)
        self.assertIn(r'\u001b',rendered)
        self.assertEqual(json.loads(json.dumps(value,ensure_ascii=True)),value)

    def test_storage_normalization_does_not_mutate_nested_payload(self):
        source={'disposition':'planned','model_override':{'provider':'missing','spec':'exact raw'},'aliases':['old']}
        canonical=canonical_metadata(source)
        canonical['model_override']['spec']='changed';canonical['aliases'].append('new')
        self.assertEqual(source['model_override']['spec'],'exact raw')
        self.assertEqual(source['aliases'],['old'])

    def test_machine_contract_agrees_with_executable_vocabulary(self):
        c=json.loads((FIXTURES/'contract.json').read_text())
        self.assertEqual(c['values'],list(VALUES))
        self.assertEqual(c['metadata_field'],'disposition')
        self.assertEqual(c['state_schema_reserved'],8)
        self.assertEqual(c['error_codes'],ERROR_CODES)
        self.assertEqual(c['authoring_command'],'disposition')
        self.assertEqual(c['advisory_command_unchanged'],'plan')
        self.assertIs(c['completion_evidence'],False)
        self.assertEqual(c['gate_dispositions'],['planned'])

    def test_default_offplan_overview_is_visible_and_not_a_completion(self):
        c=next(c for c in REPORTS if c['id']=='mixed_offplan')
        result=overview(c['world'])
        self.assertEqual(result, 'No planned implementation work is pending.\n'
            'Unplanned review: 1.\n  01.01 — Retained 01.01\n'
            'Rejected decisions: 1. Use status --disposition rejected.\n')
        self.assertNotIn('All tasks complete',result)
        self.assertNotIn('implemented',result)

    def test_reason_amendments_do_not_overwrite_earlier_history(self):
        c=self.case('rejected_reason_amendment')
        result=propose(c['world'],c['request'])
        self.assertEqual(result['world']['planning_events'][0]['reason'],'Recorded initial decision')
        self.assertEqual(result['world']['planning_events'][-1]['reason'],'Revised explicit rationale')
        again=propose(result['world'],c['request'])
        self.assertFalse(again['changed'])

    def test_new_legacy_planned_record_needs_no_fabricated_history(self):
        c=self.case('planned_same_state')
        self.assertEqual(c['world']['planning_events'],[])
        self.assertEqual(propose(c['world'],c['request'])['world'],c['world'])

    def test_every_contract_evaluation_is_provider_and_filesystem_free(self):
        from unittest import mock
        c=self.case('planned_to_unplanned')
        with mock.patch('builtins.open',side_effect=AssertionError('unexpected read')), \
             mock.patch('pathlib.Path.read_text',side_effect=AssertionError('unexpected read')), \
             mock.patch('subprocess.Popen',side_effect=AssertionError('unexpected worker')):
            result=propose(c['world'],c['request'])
            overview(result['world'])
            self.assertTrue(result['changed'])

    def test_documents_make_implementation_boundary_explicit(self):
        for name in ('PLANNING-DISPOSITIONS.md','PLANNING-DISPOSITION-STORAGE.md','PLANNING-DISPOSITION-CLI.md'):
            text=(ROOT/'docs'/name).read_text()
            self.assertIn('24.01',text)
            self.assertIn('contract',text.lower())
            self.assertIn('runtime',text.lower())
        text=(ROOT/'docs/PLANNING-DISPOSITIONS.md').read_text()
        for d in VALUES:
            self.assertIn(d,text)
        for casefile in ('storage.json','transitions.json','reports.json','cli.json'):
            self.assertIn(casefile,text)

    def test_creation_history_cannot_claim_a_previous_live_disposition(self):
        c=self.case('unplanned_to_planned')
        c['world']['planning_events'][0]['before']['01.01']='planned'
        with self.assertRaises(ContractError) as caught:
            validate(c['world'])
        self.assertEqual(caught.exception.reason,'decision_history_mismatch')

    def test_transition_history_cannot_hide_missing_creation(self):
        c=self.case('unplanned_to_planned')
        event=c['world']['planning_events'][0]
        event['kind']='transition'
        event['before']['01.01']='rejected'
        with self.assertRaises(ContractError) as caught:
            validate(c['world'])
        self.assertEqual(caught.exception.reason,'decision_history_mismatch')

    def test_transition_history_requires_nonnull_previous_disposition(self):
        c=self.case('unplanned_to_planned')
        c['world']['planning_events'][0]['kind']='transition'
        with self.assertRaises(ContractError) as caught:
            validate(c['world'])
        self.assertEqual(caught.exception.reason,'decision_history_mismatch')

    def test_amendment_history_cannot_stand_in_for_a_decision(self):
        c=self.case('unplanned_to_planned')
        c['world']['planning_events'][0]['kind']='reason_amendment'
        c['world']['planning_events'][0]['before']['01.01']='unplanned'
        with self.assertRaises(ContractError) as caught:
            validate(c['world'])
        self.assertEqual(caught.exception.reason,'decision_history_mismatch')

    def test_same_state_calls_cannot_masquerade_as_transition_history(self):
        c=self.case('planned_to_unplanned')
        result=propose(c['world'],c['request'])
        event=copy.deepcopy(result['world']['planning_events'][-1])
        event['ordinal']+=1
        event['before']['01.01']='unplanned'
        result['world']['planning_events'].append(event)
        with self.assertRaises(ContractError) as caught:
            validate(result['world'])
        self.assertEqual(caught.exception.reason,'decision_history_mismatch')

    def test_no_runtime_imports_test_only_contract(self):
        for path in (ROOT/'src').rglob('*.py'):
            self.assertNotIn('planning_disposition_contract',path.read_text(),str(path))


if __name__=='__main__':
    unittest.main()
