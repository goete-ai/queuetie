"""18.03: actual Claude workflows and negative checks on recorded evidence.

The source report is produced by real commands once per class, not synthesized.
The wrapper test repeats the complete scenario. A separate launcher test runs it through an isolated wheel built from the
verified source distribution; no unrelated release suite is required.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest

SOURCE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SOURCE / 'scripts'))
import verify_claude_provider as runner
from claude_cli_scenario import CHECKS, PHASES, command_plan, scenario_passed, validate_completed_report
from claude_cli_support import EXAMPLES, PLUGIN_EXAMPLES, RAW, WORKER_CONTROLS
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


class ClaudeCLIQualificationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = tempfile.TemporaryDirectory(prefix='qt Claude source evidence ')
        cls.addClassCleanup(cls.directory.cleanup)
        cls.output = Path(cls.directory.name) / 'evidence'
        cls.result = runner.verify(cls.output, mode='source', root=SOURCE)
        if not cls.result['passed']:
            raise AssertionError(cls.result.get('traceback', cls.result))
        cls.observed = json.loads((cls.output / 'source/scenario.json').read_text())

    def altered(self):
        return copy.deepcopy(self.observed)

    @staticmethod
    def row(report, label='standalone-bare'):
        return next(row for row in report['commands'] if row['label'] == label)

    def change_document(self, report, label, change):
        row = self.row(report, label)
        stream = 'stderr' if row['exit_code'] else 'stdout'
        data = json.loads(row[stream])
        change(data)
        row[stream] = json.dumps(data, ensure_ascii=True, indent=2) + '\n'

    def test_actual_source_has_all_phases_examples_commands_and_package_origin(self):
        self.assertTrue(scenario_passed(self.observed))
        self.assertEqual(self.observed['phases'], list(PHASES))
        self.assertCountEqual(self.observed['checks'], CHECKS)
        self.assertEqual(len(self.observed['commands']), 176)
        self.assertEqual(sum(map(len, command_plan().values())), 176)
        self.assertEqual(self.observed['example_ids'], [name for name, _ in EXAMPLES])
        self.assertTrue(self.result['source_inputs_unchanged'])
        self.assertFalse(self.result['full_suite'])
        self.assertFalse(self.result['live_service_verified'])

    def test_complete_direct_and_worker_corpora_are_counted_separately(self):
        run = self.result['runs']['source']
        self.assertEqual((run['direct_cases'], run['worker_cases'], run['worker_attempts']), (366, 348, 696))
        self.assertEqual(len(self.observed['probes'][0]['result']['cases']), 366)
        worker_pids = [pid for row in self.observed['corpus'] for pid in row['worker_pids']]
        self.assertEqual(len(set(worker_pids)), 696)
        for row in self.observed['commands']:
            for worker in row['claude_workers']:
                self.assertEqual(worker['controls'], list(WORKER_CONTROLS))

    def test_exact_raw_inline_file_stdin_and_skip_inspection_are_exercised(self):
        for label in ('inline-exact', 'file-exact', 'stdin-exact'):
            value = json.loads(self.row(self.observed, label)['stdout'])['data']
            self.assertEqual(value['model_override']['spec'], RAW)
            self.assertEqual(value['model_resolution']['description']['raw_spec'], RAW)
        for name, raw in EXAMPLES:
            value = json.loads(self.row(self.observed, 'raw-' + name)['stdout'])['data']
            self.assertEqual(value['model_override'], dict(provider='claude', spec=raw))
            self.assertNotIn('model_resolution', value)

    def test_documented_examples_and_public_plugin_examples_are_exercised(self):
        text = (SOURCE/'docs/PROVIDER-CLAUDE-WORKFLOWS.md').read_text()
        for name, raw in EXAMPLES:
            self.assertIn('| '+name+' | `'+raw+'` |', text)
        self.assertEqual(self.observed['probes'][0]['result']['examples'], list(PLUGIN_EXAMPLES))

    def test_nested_thinking_flags_budget_and_warning_semantics_cannot_drift(self):
        changes = (
            ('standalone-manual', lambda d: d['requested']['thinking'].update(budget_tokens=8192)),
            ('standalone-disabled', lambda d: d['requested'].pop('thinking')),
            ('standalone-between-tools', lambda d: d['requested']['thinking'].update(type='adaptive')),
            ('standalone-default', lambda d: d['capability_check'].update(alias_resolved=True)),
            ('standalone-plan', lambda d: d['capability_check'].update(identity_kind='snapshot')),
            ('standalone-budget-maximum', lambda d: d['capability_check'].update(unverified_options=[])),
        )
        for label, change in changes:
            value = self.altered()
            self.change_document(value, label, lambda doc: change(doc['data']['model_resolution']['description']))
            self.assertFalse(scenario_passed(value), label)
        value = self.altered()
        self.change_document(value, 'standalone-deprecated', lambda doc:
            doc['data']['model_resolution']['diagnostics'].pop())
        self.assertFalse(scenario_passed(value))

    def test_artifact_fingerprint_candidate_and_captured_data_must_agree(self):
        for change in (
            lambda p: p['artifact'].update(fingerprint='0'*64),
            lambda p: p['authorization'].update(artifact_fingerprint='0'*64),
            lambda p: p['artifact']['files'][0].update(sha256='0'*64),
            lambda p: p['selection']['selected']['candidate'].update(candidate_id='foreign'),
            lambda p: p['worker']['stdout'].update(retained_bytes=1),
            lambda p: p['runtime'].update(runtime_content_verified=True),
        ):
            value = self.altered()
            self.change_document(value, 'standalone-bare', lambda doc: change(doc['data']['model_resolution']['provenance']))
            self.assertFalse(scenario_passed(value))

    def test_inspection_cache_reuses_only_its_original_invocation_and_worker(self):
        for change in (
            lambda p: p.update(execution_requested=True),
            lambda p: p['invocation'].update(cache_hit=False),
            lambda p: p['invocation'].update(worker_observation='current_attempt'),
            lambda p: p['invocation'].update(id='foreign'),
            lambda p: p['invocation'].update(cache_key='0'*64),
            lambda p: p['worker'].update(pid=-1),
        ):
            value = self.altered()
            self.change_document(value, 'resolved-bare', lambda doc:
                change(doc['data']['unit_model']['model_resolution']['provenance']))
            self.assertFalse(scenario_passed(value))
        value = self.altered()
        self.change_document(value, 'standalone-bare', lambda doc:
            doc['data']['model_resolution']['provenance'].update(execution_requested=False))
        self.assertFalse(scenario_passed(value))

    def test_failed_receipt_validation_cannot_leave_a_persisted_success(self):
        from types import SimpleNamespace
        report = self.altered()
        report['commands'].pop()
        saved = []
        workflow = SimpleNamespace(report=report, save=lambda: saved.append(copy.deepcopy(report)))
        with self.assertRaisesRegex(ValueError, 'incomplete Claude scenario receipts'):
            validate_completed_report(workflow)
        self.assertEqual(len(saved), 1)
        self.assertFalse(saved[0]['passed'])
        self.assertEqual(saved[0]['status'], 'failed')
        self.assertIn('incomplete Claude scenario receipts', saved[0]['message'])

    def test_missing_command_fails_even_with_complete_phase_labels(self):
        value = self.altered(); value['commands'].pop(1)
        self.assertFalse(scenario_passed(value))

    def test_duplicate_command_or_token_cannot_be_new_evidence(self):
        value = self.altered(); value['commands'][1] = copy.deepcopy(value['commands'][0])
        self.assertFalse(scenario_passed(value))
        value = self.altered()
        value['commands'][-1]['guard']['token'] = value['commands'][-2]['guard']['token']
        self.assertFalse(scenario_passed(value))

    def test_missing_check_reordered_phase_or_example_fails(self):
        for key in ('checks', 'phases', 'example_ids'):
            value = self.altered(); value[key].reverse()
            if key == 'checks': value[key].pop()
            self.assertFalse(scenario_passed(value), key)

    def test_absent_inactive_wrong_pid_or_foreign_package_guard_fails(self):
        for key, bad in (('active', False), ('pid', -1), ('package', '/foreign'), ('network_blocked', False)):
            value = self.altered(); self.row(value)['guard'][key] = bad
            self.assertFalse(scenario_passed(value), key)
        value = self.altered(); self.row(value)['guard'] = None
        self.assertFalse(scenario_passed(value))

    def test_guard_policy_must_match_actual_command_kind(self):
        for key in ('ordinary', 'metadata_only'):
            value = self.altered(); self.row(value)['guard'][key] = True
            self.assertFalse(scenario_passed(value), key)

    def test_positive_host_control_requires_its_own_attempt(self):
        for mutate in (lambda row: row.update(attempts=[]),
                       lambda row: row['attempts'][0].update(token='other')):
            value = self.altered(); mutate(value['controls'][0])
            self.assertFalse(scenario_passed(value))

    def test_missing_worker_receipt_fails(self):
        value = self.altered(); self.row(value)['claude_workers'] = []
        self.assertFalse(scenario_passed(value))

    def test_worker_receipt_requires_all_controls_matching_token_and_active_guard(self):
        for key, bad in (('controls', ['network']), ('token', 'foreign'), ('active', False)):
            value = self.altered(); self.row(value)['claude_workers'][0][key] = bad
            self.assertFalse(scenario_passed(value), key)

    def test_ordinary_and_metadata_commands_are_provider_free(self):
        rows = [row for row in self.observed['commands'] if row['ordinary'] or row['metadata_only']]
        self.assertTrue(rows)
        self.assertTrue(all(row['provider_free_verified'] and not row['claude_workers'] for row in rows))
        for label in ('bundled-inventory', 'ordinary-check'):
            value = self.altered(); self.row(value, label)['claude_workers'] = self.row(value)['claude_workers']
            self.assertFalse(scenario_passed(value))

    def test_readonly_and_cleanup_receipts_are_required(self):
        value = self.altered(); self.row(value)['readonly_preserved'] = False
        self.assertFalse(scenario_passed(value))
        value = self.altered(); value['guard_removed'] = False
        self.assertFalse(scenario_passed(value))

    def test_schema_version_passed_status_and_exit_types_are_strict(self):
        for key, bad in (('schema_version', True), ('passed', 1), ('status', 'running')):
            value = self.altered(); value[key] = bad
            self.assertFalse(scenario_passed(value), key)
        value = self.altered(); self.row(value)['expected'] = False
        self.assertFalse(scenario_passed(value))

    def test_unexpected_exit_wrong_stream_or_missing_newline_fails(self):
        for key, bad in (('exit_code', 130), ('stderr', 'plugin chatter'), ('stdout', '{}')):
            value = self.altered(); self.row(value)[key] = bad
            self.assertFalse(scenario_passed(value), key)

    def test_full_envelope_identity_and_error_code_are_checked(self):
        value = self.altered()
        self.change_document(value, 'standalone-bare', lambda doc: doc.update(command='status'))
        self.assertFalse(scenario_passed(value))
        value = self.altered()
        self.change_document(value, 'standalone-duplicate', lambda doc: doc['error'].update(code='wrong'))
        self.assertFalse(scenario_passed(value))

    def test_full_description_and_raw_pair_values_are_checked(self):
        for change in (lambda doc: doc['data']['model_override'].update(spec='claude-sonnet-4-6'),
                       lambda doc: doc['data']['model_resolution']['description']['requested'].update(model='wrong')):
            value = self.altered(); self.change_document(value, 'standalone-bare', change)
            self.assertFalse(scenario_passed(value))
        value = self.altered()
        self.change_document(value, 'raw-invalid-token', lambda doc: doc['data']['model_override'].update(spec='other!'))
        self.assertFalse(scenario_passed(value))

    def test_warning_values_are_not_replaced_by_status_only_claims(self):
        value = self.altered()
        self.change_document(value, 'standalone-unknown',
            lambda doc: doc['data']['model_resolution']['diagnostics'][0].update(message='guessed'))
        self.assertFalse(scenario_passed(value))

    def test_plugin_identity_reason_and_provenance_are_checked(self):
        for change in (lambda doc: doc['data']['model_resolution']['plugin'].update(version='0'),
                       lambda doc: doc['data']['model_resolution'].update(reason='wrong'),
                       lambda doc: doc['data']['model_resolution']['provenance'].update(source='file')):
            value = self.altered(); self.change_document(value, 'standalone-bare', change)
            self.assertFalse(scenario_passed(value))

    def test_external_approval_does_not_become_bundled_authorization(self):
        value = self.altered()
        self.change_document(value, 'external-approved', lambda doc:
            doc['data']['model_resolution']['provenance']['authorization'].update(scope='bundled_installation'))
        self.assertFalse(scenario_passed(value))

    def test_host_binding_failures_cannot_manufacture_plugin_execution(self):
        for label in ('external-untrusted', 'approved-ambiguous', 'external-revoked'):
            value = self.altered()
            self.change_document(value, label, lambda doc: doc['data']['model_resolution'].update(description={}))
            self.assertFalse(scenario_passed(value), label)

    def test_skip_cannot_claim_validation_or_change_raw_input(self):
        value = self.altered()
        self.change_document(value, 'skip-invalid-token', lambda doc:
            doc['data']['model_validation']['results'][0]['model_resolution'].update(status='valid'))
        self.assertFalse(scenario_passed(value))

    def test_direct_probe_requires_real_guard_and_matching_package(self):
        for key, bad in (('active', False), ('pid', -1), ('package', '/foreign'), ('network_blocked', False)):
            value = self.altered(); value['probes'][0]['guard'][key] = bad
            self.assertFalse(scenario_passed(value), key)

    def test_direct_probe_stdout_and_parsed_result_must_agree(self):
        value = self.altered(); value['probes'][0]['stdout'] = '{}\n'
        self.assertFalse(scenario_passed(value))

    def test_direct_probe_cannot_omit_duplicate_or_alter_fixture_results(self):
        for mutate in (lambda data: data['cases'].pop(),
                       lambda data: data['cases'].__setitem__(1, copy.deepcopy(data['cases'][0])),
                       lambda data: data['cases'][0]['actual'].update(description={})):
            value = self.altered(); probe = value['probes'][0]
            mutate(probe['result']); probe['stdout'] = json.dumps(probe['result']) + '\n'
            self.assertFalse(scenario_passed(value))

    def test_packaged_data_digest_size_and_examples_must_match_source(self):
        for mutate in (lambda data: data['package_data']['claude.py'].update(sha256='0' * 64),
                       lambda data: data['package_data'].pop('claude_data/sources.json'),
                       lambda data: data['examples'].reverse()):
            value = self.altered(); probe = value['probes'][0]
            mutate(probe['result']); probe['stdout'] = json.dumps(probe['result']) + '\n'
            self.assertFalse(scenario_passed(value))

    def test_worker_corpus_requires_all_suites_and_cases(self):
        value = self.altered(); value['corpus'].pop()
        self.assertFalse(scenario_passed(value))
        value = self.altered()
        self.change_document(value, 'conformance-1', lambda doc: doc['data']['conformance']['cases'].pop())
        self.assertFalse(scenario_passed(value))

    def test_conformance_hashes_are_compared_with_full_expected_values(self):
        value = self.altered()
        def change(doc):
            for row in doc['data']['conformance']['cases'][0]['runs']:
                row['result_sha256'] = '0' * 64
        self.change_document(value, 'conformance-1', change)
        self.assertFalse(scenario_passed(value))

    def test_worker_repetitions_and_pid_receipts_cannot_be_reused(self):
        for change in (lambda doc: doc['data']['conformance']['cases'][0]['runs'][1].update(repetition=1),
                       lambda doc: doc['data']['conformance']['cases'][0]['runs'][0].update(worker_pid=-1)):
            value = self.altered(); self.change_document(value, 'conformance-1', change)
            self.assertFalse(scenario_passed(value))

    def test_conformance_chatter_failure_or_changed_suite_cannot_pass(self):
        for change in (lambda doc: doc['data']['conformance'].update(suite_sha256='0' * 64),
                       lambda doc: doc['data']['conformance']['cases'][0]['runs'][0].update(stderr_bytes=1),
                       lambda doc: doc['data']['conformance'].update(passed=False)):
            value = self.altered(); self.change_document(value, 'conformance-1', change)
            self.assertFalse(scenario_passed(value))

    def test_malformed_report_shapes_return_false_without_raising(self):
        for value in (None, False, [], {}, 'passed'):
            self.assertFalse(scenario_passed(value))
        for key, bad in (('checks', [[]]), ('commands', [None]), ('controls', None), ('probes', [None])):
            value = self.altered(); value[key] = bad
            self.assertFalse(scenario_passed(value), key)


class ClaudeCLILauncherTests(unittest.TestCase):
    def test_fresh_and_reused_wrapper_run_complete_corpus_without_vendor_sdks(self):
        with tempfile.TemporaryDirectory(prefix='qt Claude wrapper evidence ') as folder:
            output = Path(folder) / 'evidence'
            result = runner.verify(output, mode='wrapper', root=SOURCE)
            self.assertTrue(result['passed'], result.get('traceback', result))
            run = result['runs']['wrapper']
            self.assertTrue(run['wrapper_reused'])
            self.assertEqual(run['worker_attempts'], 696)
            self.assertFalse(any(run['vendor_sdk_present'].values()))
            scenario = json.loads((output / 'wrapper/scenario.json').read_text())
            self.assertTrue(scenario_passed(scenario))
            self.assertTrue(all('/.venv' in row['guard']['prefix'] for row in scenario['commands']))

    def test_isolated_sdist_built_wheel_runs_complete_corpus_without_source_imports(self):
        with tempfile.TemporaryDirectory(prefix='qt Claude wheel evidence ') as folder:
            output = Path(folder) / 'evidence'
            result = runner.verify(output, mode='wheel', root=SOURCE)
            self.assertTrue(result['passed'], result.get('traceback', result))
            run = result['runs']['wheel']
            self.assertEqual(run['worker_attempts'], 696)
            self.assertEqual(run['direct_cases'], 366)
            self.assertTrue(run['artifacts']['built_from_verified_sdist'])
            self.assertTrue(run['source_imports_absent'])
            self.assertFalse(any(run['vendor_sdk_present'].values()))
            scenario = json.loads((output / 'wheel/scenario.json').read_text())
            self.assertTrue(scenario_passed(scenario))
            self.assertTrue(all('site-packages' in row['guard']['package'] for row in scenario['commands']))
            for row in scenario['commands']:
                self.assertFalse(any(str(SOURCE) in entry for entry in row['guard']['sys_path']))

    def test_existing_evidence_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / 'evidence'; output.mkdir()
            sentinel = output / 'original'; sentinel.write_text('unchanged')
            with self.assertRaises(FileExistsError):
                runner.verify(output, mode='source', root=SOURCE)
            self.assertEqual(sentinel.read_text(), 'unchanged')
            self.assertEqual(list(output.iterdir()), [sentinel])

    def test_unknown_mode_is_rejected_without_creating_evidence(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / 'evidence'
            with self.assertRaises(ValueError):
                runner.verify(output, mode='invented', root=SOURCE)
            self.assertFalse(output.exists())

    def test_output_cannot_overwrite_source_inputs(self):
        with self.assertRaises(ValueError):
            runner.verify(SOURCE, mode='source', root=SOURCE)
        with self.assertRaises(ValueError):
            runner.verify(SOURCE / 'tests' / 'unsafe-evidence', mode='source', root=SOURCE)
        self.assertFalse((SOURCE / 'tests' / 'unsafe-evidence').exists())


if __name__ == '__main__':
    unittest.main()
