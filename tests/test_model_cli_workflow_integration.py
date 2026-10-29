"""Continuous workflow and fail-closed receipts in source and fresh/reused wrapper.

The installed-wheel repetition is part of the retained distribution test. These
mutation tests use an actually executed source report, not placeholder evidence.
"""
from __future__ import annotations
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest

SOURCE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(SOURCE/'scripts'))
import verify_model_cli as runner
from model_cli_workflow_scenario import PHASE_COUNTS, scenario_passed
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


class ModelCLIWorkflowSourceEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory=tempfile.TemporaryDirectory(prefix='qt complete source evidence ')
        cls.addClassCleanup(cls.directory.cleanup)
        cls.output=Path(cls.directory.name)/'evidence'
        cls.result=runner.verify(cls.output,mode='source',root=SOURCE)
        if not cls.result['passed']:
            raise AssertionError(cls.result.get('traceback',cls.result))
        cls.observed=json.loads((cls.output/'source/scenario.json').read_text())

    def altered(self):
        return copy.deepcopy(self.observed)

    def test_actual_source_run_has_complete_commands_controls_and_barriers(self):
        self.assertTrue(scenario_passed(self.observed))
        self.assertEqual(len(self.observed['commands']),sum(PHASE_COUNTS.values()))
        self.assertEqual(len(self.observed['checks']),40)
        self.assertEqual(len(self.observed['barriers']),6)
        self.assertEqual(len(self.observed['controls']),6)
        self.assertTrue(self.result['source_inputs_unchanged'])
        self.assertFalse(self.result['full_suite'])

    def test_missing_command_cannot_be_replaced_by_completed_phase_labels(self):
        value=self.altered();value['commands'].pop(1)
        self.assertFalse(scenario_passed(value))

    def test_duplicate_command_or_token_is_not_counted_as_new_evidence(self):
        value=self.altered();value['commands'][1]=copy.deepcopy(value['commands'][0])
        self.assertFalse(scenario_passed(value))

    def test_missing_inactive_or_wrong_pid_guard_fails_closed(self):
        for guard in (None,{},dict(self.observed['commands'][0]['guard'],active=False),
                      dict(self.observed['commands'][0]['guard'],pid=-1)):
            with self.subTest(guard=guard):
                value=self.altered();value['commands'][0]['guard']=guard
                self.assertFalse(scenario_passed(value))

    def test_foreign_package_or_inconsistent_guard_policy_fails(self):
        for key,bad in (('package','/other/package'),('network_blocked',False),('ordinary',True)):
            value=self.altered();value['commands'][0]['guard'][key]=bad
            self.assertFalse(scenario_passed(value),key)

    def test_unexpected_exit_or_contaminated_stream_fails_despite_passed_label(self):
        for key,bad in (('exit_code',130),('stderr','plugin chatter'),('stdout','{}\n'),('expected',False)):
            value=self.altered();value['commands'][0][key]=bad
            self.assertFalse(scenario_passed(value),key)

    def test_missing_assertion_or_reordered_phase_fails(self):
        for key,bad in (('checks',self.observed['checks'][:-1]),('phases',list(reversed(self.observed['phases'])))):
            value=self.altered();value[key]=bad
            self.assertFalse(scenario_passed(value),key)

    def test_absent_or_wrong_positive_control_attempt_fails(self):
        value=self.altered();value['controls'][0]['attempts']=[]
        self.assertFalse(scenario_passed(value))
        value=self.altered();value['controls'][0]['attempts'][0]['token']='other'
        self.assertFalse(scenario_passed(value))

    def test_missing_worker_network_control_or_credential_violation_fails(self):
        value=self.altered();value['worker_events']=[r for r in value['worker_events'] if r['kind']!='network_denied']
        self.assertFalse(scenario_passed(value))
        value=self.altered();value['worker_events'][0]['credential_free']=False
        self.assertFalse(scenario_passed(value))

    def test_phantom_barrier_or_unpreserved_conflict_fails(self):
        value=self.altered();value['barriers'][1]['token']='invented'
        self.assertFalse(scenario_passed(value))
        value=self.altered();value['barriers'][1]['preserved_on_conflict']=False
        self.assertFalse(scenario_passed(value))

    def test_readonly_or_provider_free_claim_requires_observed_preservation(self):
        value=self.altered()
        row=next(r for r in value['commands'] if r.get('readonly'))
        row['readonly_preserved']=False
        self.assertFalse(scenario_passed(value))
        value=self.altered()
        row=next(r for r in value['commands'] if r['ordinary'])
        row.pop('provider_free_verified')
        self.assertFalse(scenario_passed(value))

    def test_cleanup_and_strict_schema_are_required(self):
        for key,bad in (('guard_removed',False),('schema_version',True),('passed',1),('status','running')):
            value=self.altered();value[key]=bad
            self.assertFalse(scenario_passed(value),key)

    def test_malformed_report_shapes_return_false_instead_of_raising(self):
        for value in (None,False,[],{},'passed'):
            self.assertFalse(scenario_passed(value))
        for key,bad in (('checks',[[]]),('commands',[None]),('controls',None),('barriers',[None]),('worker_events',[None])):
            value=self.altered();value[key]=bad
            self.assertFalse(scenario_passed(value),key)


class ModelCLIWorkflowWrapperTests(unittest.TestCase):
    def test_fresh_wrapper_reuses_environment_and_runs_identical_workflow(self):
        with tempfile.TemporaryDirectory(prefix='qt complete wrapper evidence ') as directory:
            output=Path(directory)/'evidence'
            result=runner.verify(output,mode='wrapper',root=SOURCE)
            self.assertTrue(result['passed'],result.get('traceback',result))
            self.assertTrue(result['runs']['wrapper']['wrapper_reused'])
            scenario=json.loads((output/'wrapper/scenario.json').read_text())
            self.assertTrue(scenario_passed(scenario))
            self.assertTrue(all('/.venv' in r['guard']['prefix'] for r in scenario['commands']))
