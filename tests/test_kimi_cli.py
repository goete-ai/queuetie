"""20.03: actual Kimi workflows and negative checks on recorded evidence.

The source report is produced by real commands once per class, not synthesized.
The wrapper test repeats the complete scenario. A separate launcher test runs it through an isolated wheel built from the
verified source distribution; no unrelated release suite is required.
"""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

SOURCE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SOURCE / 'scripts'))
import verify_kimi_provider as runner
from kimi_cli_scenario import CHECKS, PHASES, command_plan, scenario_passed, validate_completed_report
from kimi_cli_support import EXAMPLES, PLUGIN_EXAMPLES, RAW, WORKER_CONTROLS
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


class KimiCLIQualificationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = tempfile.TemporaryDirectory(prefix='qt Kimi source evidence ')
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
        self.assertEqual(len(self.observed['commands']), 243)
        self.assertEqual(sum(map(len, command_plan().values())), 243)
        self.assertEqual(self.observed['example_ids'], [name for name, _ in EXAMPLES])
        self.assertTrue(self.result['source_inputs_unchanged'])
        self.assertFalse(self.result['full_suite'])
        self.assertFalse(self.result['live_service_verified'])

    def test_complete_direct_and_worker_corpora_are_counted_separately(self):
        run = self.result['runs']['source']
        self.assertEqual((run['direct_cases'], run['worker_cases'], run['worker_attempts']), (378, 355, 710))
        self.assertEqual(len(self.observed['probes'][0]['result']['cases']), 378)
        worker_pids = [pid for row in self.observed['corpus'] for pid in row['worker_pids']]
        self.assertEqual(len(set(worker_pids)), 710)
        for row in self.observed['commands']:
            for worker in row['kimi_workers']:
                self.assertEqual(worker['controls'], list(WORKER_CONTROLS))

    def test_exact_raw_inline_file_stdin_and_skip_inspection_are_exercised(self):
        for label in ('inline-exact', 'file-exact', 'stdin-exact'):
            value = json.loads(self.row(self.observed, label)['stdout'])['data']
            self.assertEqual(value['model_override']['spec'], RAW)
            self.assertEqual(value['model_resolution']['description']['raw_spec'], RAW)
        for name, raw in EXAMPLES:
            value = json.loads(self.row(self.observed, 'raw-' + name)['stdout'])['data']
            self.assertEqual(value['model_override'], dict(provider='kimi', spec=raw))
            self.assertNotIn('model_resolution', value)

    def test_documented_examples_and_public_plugin_examples_are_exercised(self):
        text = (SOURCE/'docs/PROVIDER-KIMI-WORKFLOWS.md').read_text()
        for name, raw in EXAMPLES:
            self.assertIn('| '+name+' | `'+raw+'` |', text)
        self.assertIn(f'**{len(self.observed["commands"])} CLI commands**', text)
        self.assertIn('PROVIDER-KIMI-WORKFLOWS.md', (SOURCE/'docs/README.md').read_text())
        self.assertIn('PROVIDER-KIMI-WORKFLOWS.md', (SOURCE/'docs/PROVIDER-KIMI.md').read_text())
        self.assertEqual(self.observed['probes'][0]['result']['examples'], list(PLUGIN_EXAMPLES))

    def test_kimi_presence_null_surface_and_uncertainty_semantics_cannot_drift(self):
        changes = (
            ('standalone-bare', lambda d: d['requested'].update(surface='chat-completions')),
            ('standalone-chat-only', lambda d: d['requested'].update(reasoning_effort='max')),
            ('standalone-keep-null', lambda d: d['requested']['thinking'].update(keep='null')),
            ('standalone-keep-null', lambda d: d['requested']['thinking'].update(type='enabled')),
            ('standalone-keep-null', lambda d: d.update(omitted_paths=['reasoning_effort'])),
            ('standalone-full-thinking', lambda d: d['requested']['thinking'].pop('keep')),
            ('standalone-partial-thinking', lambda d: d['capability_check'].update(uncertainties=[])),
            ('standalone-partial-thinking', lambda d: d['capability_check'].update(unverified_options=[])),
            ('standalone-keep-only-conflict', lambda d: d['requested']['thinking'].update(type='enabled')),
            ('standalone-uncertain-combination', lambda d: d['capability_check'].update(uncertainties=[])),
            ('standalone-messages-conflict', lambda d: d['capability_check'].update(surface_status='documented')),
            ('standalone-responses-effort', lambda d: d['capability_check'].update(documented_options=['surface','reasoning_effort'])),
            ('standalone-symbolic', lambda d: d['capability_check'].update(alias_resolved=True)),
            ('standalone-code-chat', lambda d: d['requested'].update(model='kimi-k3')),
            ('standalone-chat-only', lambda d: d['documented_defaults']['reasoning_effort'].update(value='high')),
        )
        for label, change in changes:
            with self.subTest(label=label):
                value = self.altered()
                self.change_document(value, label, lambda doc: change(doc['data']['model_resolution']['description']))
                self.assertFalse(scenario_passed(value), label)
        for label in ('responses-effort','messages-thinking','messages-conflict',
                      'partial-thinking','keep-only-conflict','uncertain-combination','unknown-controls'):
            value = self.altered()
            self.change_document(value, 'standalone-'+label, lambda doc:
                doc['data']['model_resolution']['diagnostics'].pop())
            self.assertFalse(scenario_passed(value), label)

    def test_reject_policy_remains_exact_name_only_with_surface_and_symbolic_warnings(self):
        for label in ('symbolic-under-reject', 'unverified-under-reject'):
            data = json.loads(self.row(self.observed, label)['stdout'])['data']
            self.assertEqual(data['model_resolution']['status'], 'valid')
            self.assertTrue(data['model_resolution']['diagnostics'])
        rejected = json.loads(self.row(self.observed, 'unsupported-under-reject')['stderr'])['error']
        self.assertEqual(rejected['details']['model_resolution']['reason'], 'invalid_model_spec')

    def test_boolean_integer_aliases_and_nonfinite_values_are_rejected(self):
        for change in (
            lambda r: r['plugin'].update(api_version=True),
            lambda r: r['description']['capability_check'].update(service_verified=0),
            lambda r: r['provenance']['worker'].update(returncode=False),
            lambda r: r['provenance']['worker']['stdout'].update(retained_bytes=False),
            lambda r: r['description']['capability_check'].update(service_verified=float('nan')),
        ):
            value = self.altered()
            self.change_document(value, 'standalone-bare', lambda doc: change(doc['data']['model_resolution']))
            self.assertFalse(scenario_passed(value))

    def test_duplicate_raw_json_members_cannot_disappear_during_report_validation(self):
        value = self.altered()
        row = self.row(value)
        document = json.loads(row['stdout'])
        row['stdout'] = '{"schema_version":1,' + json.dumps(document,ensure_ascii=True)[1:] + '\n'
        self.assertFalse(scenario_passed(value))

    def test_host_error_diagnostic_message_and_severity_are_exact(self):
        for field,bad in (('message','wrong host message'),('severity','warning')):
            value = self.altered()
            self.change_document(value,'standalone-unsupported',lambda doc:
                doc['error']['details']['model_resolution']['diagnostics'][0].update({field:bad}))
            self.assertFalse(scenario_passed(value))

    def test_credential_free_host_and_worker_receipts_are_required(self):
        value = self.altered()
        self.row(value)['guard']['environment_keys'].append('MOONSHOT_API_KEY')
        self.assertFalse(scenario_passed(value))
        value = self.altered()
        self.row(value)['kimi_workers'][0]['environment_keys'].append('CLIENT_MODEL')
        self.assertFalse(scenario_passed(value))

    def test_disabled_and_changed_external_artifacts_never_execute_or_publish(self):
        for label,reason in (('disabled-bundled','provider_disabled'),('external-stale','provider_artifact_error')):
            row = self.row(self.observed,label)
            self.assertEqual(row['kimi_workers'],[])
            self.assertEqual(json.loads(row['stdout'])['data']['model_resolution']['reason'],reason)
            value = self.altered()
            self.change_document(value,label,lambda doc:
                doc['data']['model_resolution']['provenance'].update(execution_requested=True))
            self.assertFalse(scenario_passed(value))
            value=self.altered()
            receipt=copy.deepcopy(self.row(value)['kimi_workers'][0])
            receipt['token']=self.row(value,label)['guard']['token']
            self.row(value,label)['kimi_workers']=[receipt]
            self.assertFalse(scenario_passed(value))
        restored = json.loads(self.row(self.observed,'external-restored')['stdout'])['data']
        self.assertEqual(restored['model_resolution']['status'],'valid')
        self.assertEqual(restored['model_resolution']['provenance']['source'],'file')

    def test_artifact_fingerprint_candidate_and_captured_data_must_agree(self):
        for change in (
            lambda p: p['artifact'].update(fingerprint='0'*64),
            lambda p: p['authorization'].update(artifact_fingerprint='0'*64),
            lambda p: p['artifact']['files'][0].update(sha256='0'*64),
            lambda p: p['selection']['selected']['candidate'].update(candidate_id='foreign'),
            lambda p: p['worker']['stdout'].update(retained_bytes=1),
            lambda p: p['runtime'].update(runtime_content_verified=True),
            lambda p: p['runtime'].update(package_directory='/foreign'),
            lambda p: p['runtime'].update(executable='/foreign/python'),
            lambda p: p['configuration'].update(provider_settings_fingerprint='0'*64),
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
        with self.assertRaisesRegex(ValueError, 'incomplete Kimi scenario receipts'):
            validate_completed_report(workflow)
        self.assertEqual(len(saved), 1)
        self.assertFalse(saved[0]['passed'])
        self.assertEqual(saved[0]['status'], 'failed')
        self.assertIn('incomplete Kimi scenario receipts', saved[0]['message'])

    def test_valid_memory_replaces_and_rechecks_an_incomplete_persisted_snapshot(self):
        from types import SimpleNamespace
        report=self.altered(); stale=self.altered()
        stale['commands'].pop(); stale.update(passed=False,status='running',guard_removed=False)
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'scenario.json'
            path.write_text(json.dumps(stale))
            saved=[]
            def save():
                saved.append(copy.deepcopy(report))
                path.write_text(json.dumps(report,ensure_ascii=True)+'\n')
            workflow=SimpleNamespace(report=report,report_path=path,save=save)
            validate_completed_report(workflow)
            persisted=json.loads(path.read_text())
            self.assertEqual(len(saved),1)
            self.assertEqual(persisted,report)
            self.assertTrue(scenario_passed(persisted))

    def test_valid_memory_cannot_hide_a_writer_that_persists_incomplete_receipts(self):
        from types import SimpleNamespace
        report=self.altered(); stale=self.altered()
        stale['commands'].pop(); stale.update(passed=False,status='running',guard_removed=False)
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'scenario.json'; saved=[]
            def save():
                saved.append(copy.deepcopy(report))
                path.write_text(json.dumps(stale if len(saved)==1 else report,ensure_ascii=True)+'\n')
            workflow=SimpleNamespace(report=report,report_path=path,save=save)
            with self.assertRaisesRegex(ValueError,'persisted Kimi scenario differs'):
                validate_completed_report(workflow)
            self.assertEqual(len(saved),2)
            self.assertFalse(saved[-1]['passed'])
            self.assertEqual(saved[-1]['status'],'failed')
            self.assertFalse(json.loads(path.read_text())['passed'])

    def test_launch_success_requires_complete_persisted_scenario_and_matching_counts_hash(self):
        launch=self.result['runs']['source']
        self.assertEqual(runner.read_qualified_scenario(self.output/'source/scenario.json',launch),self.observed)
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'scenario.json'
            stale=self.altered(); stale['commands'].pop()
            path.write_text(json.dumps(stale,ensure_ascii=True)+'\n')
            with self.assertRaisesRegex(ValueError,'incomplete persisted Kimi scenario'):
                runner.read_qualified_scenario(path,launch)
            path.write_bytes((self.output/'source/scenario.json').read_bytes())
            for field,bad in (('commands',244),('checks',0),('controls',0),
                              ('direct_cases',377),('worker_cases',354),('worker_attempts',709),
                              ('scenario_sha256','0'*64),('passed',1)):
                changed=copy.deepcopy(launch); changed[field]=bad
                with self.assertRaisesRegex(ValueError,'disagrees with launch result: '+field):
                    runner.read_qualified_scenario(path,changed)
            path.write_bytes(path.read_bytes()+b' ')
            self.assertNotEqual(hashlib.sha256(path.read_bytes()).hexdigest(),launch['scenario_sha256'])
            with self.assertRaisesRegex(ValueError,'disagrees with launch result: scenario_sha256'):
                runner.read_qualified_scenario(path,launch)

    def test_launch_receipts_bind_requested_mode_and_observed_interpreter(self):
        path = self.output / 'source/scenario.json'
        launch = self.result['runs']['source']
        self.assertEqual(runner.read_qualified_scenario(path, launch, mode='source'), self.observed)
        for field, bad in (
            ('mode', 'wrapper'), ('mode', 'wheel'), ('mode', None),
            ('python', '/foreign/python'), ('prefix', '/foreign'),
            ('source_imports_absent', True), ('source_imports_absent', 0),
            ('wrapper_reused', True), ('wrapper_reused', False),
        ):
            with self.subTest(field=field, value=bad):
                changed = copy.deepcopy(launch)
                changed[field] = bad
                with self.assertRaisesRegex(ValueError, 'disagrees with launch result: ' + field):
                    runner.read_qualified_scenario(path, changed, mode='source')
        for field in ('mode', 'python', 'prefix', 'source_imports_absent', 'wrapper_reused'):
            with self.subTest(missing=field):
                changed = copy.deepcopy(launch)
                del changed[field]
                with self.assertRaisesRegex(ValueError, 'disagrees with launch result: ' + field):
                    runner.read_qualified_scenario(path, changed, mode='source')
        for mode in ('wrapper', 'wheel'):
            with self.subTest(requested=mode):
                with self.assertRaisesRegex(ValueError, 'disagrees with launch result: mode'):
                    runner.read_qualified_scenario(path, launch, mode=mode)
        for mode in ('invented', 1, False):
            with self.subTest(unknown=mode):
                with self.assertRaisesRegex(ValueError, 'unknown Kimi launch mode'):
                    runner.read_qualified_scenario(path, launch, mode=mode)
        changed = copy.deepcopy(launch)
        del changed['mode']
        with self.assertRaisesRegex(ValueError, 'unknown Kimi launch mode'):
            runner.read_qualified_scenario(path, changed)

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
        value = self.altered(); self.row(value)['kimi_workers'] = []
        self.assertFalse(scenario_passed(value))

    def test_worker_receipt_requires_all_controls_matching_token_and_active_guard(self):
        for key, bad in (('controls', ['network']), ('token', 'foreign'), ('active', False)):
            value = self.altered(); self.row(value)['kimi_workers'][0][key] = bad
            self.assertFalse(scenario_passed(value), key)

    def test_ordinary_and_metadata_commands_are_provider_free(self):
        rows = [row for row in self.observed['commands'] if row['ordinary'] or row['metadata_only']]
        self.assertTrue(rows)
        self.assertTrue(all(row['provider_free_verified'] and not row['kimi_workers'] for row in rows))
        for label in ('bundled-inventory', 'ordinary-check'):
            value = self.altered(); self.row(value, label)['kimi_workers'] = self.row(value)['kimi_workers']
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

    def test_strict_rejections_cannot_be_rewritten_as_successful_receipts(self):
        # Mutate real failed CLI invocations into internally consistent success
        # envelopes. Their invalid resolutions and actual workers are retained;
        # the scenario plan must still require the observed rejection contract.
        labels = [row['label'] for row in self.observed['commands'] if row['exit_code']==2]
        self.assertTrue(labels)
        for label in labels:
            with self.subTest(label=label):
                value = self.altered()
                row = self.row(value, label)
                document = json.loads(row['stderr'])
                self.assertEqual(row['expected'], 2)
                self.assertFalse(document['ok'])
                rewritten = dict(schema_version=1, command=document['command'], ok=True,
                    exit_code=0, data=document['error'].get('details', {}))
                row.update(expected=0, exit_code=0, stderr='',
                    stdout=json.dumps(rewritten, ensure_ascii=True, indent=2)+'\n')
                self.assertFalse(scenario_passed(value))

    def test_recorded_command_cannot_be_relabelled_with_its_envelope(self):
        for label in ('standalone-bare', 'author-bare', 'raw-bare', 'unknown-edit-rejected',
                      'external-review', 'conformance-1', 'ordinary-check'):
            with self.subTest(label=label):
                value = self.altered()
                row = self.row(value, label)
                row['command'] = 'status' if row['command']!='status' else 'model'
                self.change_document(value, label, lambda doc: doc.update(command=row['command']))
                self.assertFalse(scenario_passed(value))

    def test_guard_control_exit_cannot_be_relabelled_as_success_or_another_failure(self):
        for code in (0, 2):
            with self.subTest(exit_code=code):
                value = self.altered()
                value['controls'][0].update(expected=code, exit_code=code)
                self.assertFalse(scenario_passed(value))

    def test_full_description_and_raw_pair_values_are_checked(self):
        for change in (lambda doc: doc['data']['model_override'].update(spec='kimi-k2.6'),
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

    def test_direct_probe_runtime_values_must_match_its_actual_guard(self):
        for key, bad in (('executable','/foreign/python'),('prefix','/foreign'),('sys_path',[False])):
            with self.subTest(key=key):
                value = self.altered(); probe = value['probes'][0]
                probe['result'][key] = bad
                probe['stdout'] = json.dumps(probe['result'])+'\n'
                self.assertFalse(scenario_passed(value))
        for key, bad in (('pid',True),('token',None),('ordinary',True),('metadata_only',True)):
            value = self.altered(); value['probes'][0]['guard'][key] = bad
            self.assertFalse(scenario_passed(value), key)
        value = self.altered()
        value['probes'][0]['guard']['token'] = self.row(value)['guard']['token']
        self.assertFalse(scenario_passed(value))

    def test_direct_probe_cannot_omit_duplicate_or_alter_fixture_results(self):
        for mutate in (lambda data: data['cases'].pop(),
                       lambda data: data['cases'].__setitem__(1, copy.deepcopy(data['cases'][0])),
                       lambda data: data['cases'][0]['actual'].update(description={})):
            value = self.altered(); probe = value['probes'][0]
            mutate(probe['result']); probe['stdout'] = json.dumps(probe['result']) + '\n'
            self.assertFalse(scenario_passed(value))

    def test_complete_direct_diagnostic_values_are_checked(self):
        value=self.altered(); probe=value['probes'][0]
        case=next(c for c in probe['result']['cases'] if c['accepted'] and c['diagnostics'])
        case['diagnostics'][0]['message']='wrong warning'
        probe['stdout']=json.dumps(probe['result'])+'\n'
        self.assertFalse(scenario_passed(value))

    def test_packaged_data_digest_size_and_examples_must_match_source(self):
        for mutate in (lambda data: data['package_data']['kimi.py'].update(sha256='0' * 64),
                       lambda data: data['package_data']['kimi.py'].update(size=True),
                       lambda data: data['identity'].update(api_version=True),
                       lambda data: data['package_data'].pop('kimi_data/sources.json'),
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


class KimiCLILauncherTests(unittest.TestCase):
    def test_fresh_and_reused_wrapper_run_complete_corpus_without_vendor_sdks(self):
        with tempfile.TemporaryDirectory(prefix='qt Kimi wrapper evidence ') as folder:
            output = Path(folder) / 'evidence'
            result = runner.verify(output, mode='wrapper', root=SOURCE)
            self.assertTrue(result['passed'], result.get('traceback', result))
            run = result['runs']['wrapper']
            self.assertTrue(run['wrapper_reused'])
            self.assertEqual(run['worker_attempts'], 710)
            self.assertFalse(any(run['vendor_sdk_present'].values()))
            scenario = json.loads((output / 'wrapper/scenario.json').read_text())
            self.assertTrue(scenario_passed(scenario))
            self.assertTrue(all('/.venv' in row['guard']['prefix'] for row in scenario['commands']))

    def test_isolated_sdist_built_wheel_runs_complete_corpus_without_source_imports(self):
        with tempfile.TemporaryDirectory(prefix='qt Kimi wheel evidence ') as folder:
            output = Path(folder) / 'evidence'
            result = runner.verify(output, mode='wheel', root=SOURCE)
            self.assertTrue(result['passed'], result.get('traceback', result))
            run = result['runs']['wheel']
            self.assertEqual(run['worker_attempts'], 710)
            self.assertEqual(run['direct_cases'], 378)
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
