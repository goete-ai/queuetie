"""21.03/G21.1: real CLI qualification and integrity of its reported evidence.

One source scenario executes the documented examples and complete provider
corpus. The negative tests edit copies of that observed report, checking that a
missing command, changed meaning or unearned success cannot pass qualification.
Launcher tests repeat the scenario through the wrapper and isolated wheel.
"""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest

SOURCE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SOURCE / 'scripts'))
import verify_deepseek_provider as runner
from deepseek_cli_scenario import (
    CHECKS, PHASES, command_plan, scenario_passed, validate_completed_report,
)
from deepseek_cli_support import EXAMPLES, PLUGIN_EXAMPLES, RAW, WORKER_CONTROLS
from path_fixtures import within
from release_support import same_location
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


class DeepSeekCLIQualificationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = tempfile.TemporaryDirectory(prefix='qt DeepSeek source evidence ')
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

    @staticmethod
    def example_label(raw, prefix='standalone-'):
        return prefix + next(name for name, value in EXAMPLES if value == raw)

    def change_document(self, report, label, change):
        row = self.row(report, label)
        stream = 'stderr' if row['exit_code'] else 'stdout'
        document = json.loads(row[stream])
        change(document)
        row[stream] = json.dumps(document, ensure_ascii=True, indent=2) + '\n'

    def test_real_source_covers_commands_examples_and_distinct_direct_worker_corpora(self):
        self.assertTrue(scenario_passed(self.observed))
        self.assertEqual(self.observed['phases'], list(PHASES))
        self.assertCountEqual(self.observed['checks'], CHECKS)
        self.assertEqual(len(self.observed['commands']), sum(map(len, command_plan().values())))
        self.assertEqual(self.observed['example_ids'], [name for name, _ in EXAMPLES])
        run = self.result['runs']['source']
        self.assertEqual((run['direct_cases'], run['worker_cases'], run['worker_attempts']),
                         (396, 369, 738))
        self.assertEqual(len(self.observed['probes'][0]['result']['cases']), 396)
        worker_pids = [pid for row in self.observed['corpus'] for pid in row['worker_pids']]
        self.assertEqual(len(worker_pids), 738)
        self.assertEqual(len(set(worker_pids)), 738)
        self.assertTrue(self.result['source_inputs_unchanged'])
        self.assertFalse(self.result['full_suite'])
        self.assertFalse(self.result['live_service_verified'])

    def test_documented_and_public_plugin_examples_are_the_executed_literals(self):
        text = (SOURCE / 'docs/PROVIDER-DEEPSEEK.md').read_text()
        for name, raw in EXAMPLES:
            with self.subTest(example=name):
                self.assertIn('| ' + name + ' | `' + raw + '` |', text)
        self.assertEqual(self.observed['probes'][0]['result']['examples'], list(PLUGIN_EXAMPLES))
        self.assertIn('PROVIDER-DEEPSEEK.md#documented-examples', (SOURCE / 'docs/README.md').read_text())
        self.assertIn('PROVIDER-DEEPSEEK.md#reproduce-the-qualification',
                      (SOURCE / 'docs/PROVIDER-DEEPSEEK-GRAMMAR.md').read_text())

    def test_exact_inline_file_stdin_and_raw_inspection_preserve_all_input(self):
        for label in ('inline-exact', 'file-exact', 'stdin-exact'):
            value = json.loads(self.row(self.observed, label)['stdout'])['data']
            self.assertEqual(value['model_override'], {'provider': 'deepseek', 'spec': RAW})
            self.assertEqual(value['model_resolution']['description']['raw_spec'], RAW)
        for name, raw in EXAMPLES:
            with self.subTest(example=name):
                value = json.loads(self.row(self.observed, 'raw-' + name)['stdout'])['data']
                self.assertEqual(value['model_override'], {'provider': 'deepseek', 'spec': raw})
                self.assertNotIn('model_resolution', value)

    def test_deepseek_omission_aliases_and_uncertainty_cannot_be_normalized_away(self):
        # These facts distinguish DeepSeek's fixed surface and literal aliases
        # from a host default or an asserted effective service configuration.
        changes = (
            ('deepseek-flash', lambda d: d['requested'].update(thinking={'type': 'enabled'})),
            ('deepseek-flash', lambda d: d.update(omitted=[])),
            ('{"model":"deepseek-flash","reasoning_effort":"none"}',
             lambda d: d['requested'].update(thinking={'type': 'disabled'})),
            ('{"model":"deepseek-v4-flash","reasoning_effort":"medium"}',
             lambda d: d['requested'].update(model='deepseek-flash')),
            ('{"model":"deepseek-v4-flash","reasoning_effort":"medium"}',
             lambda d: d['requested'].update(reasoning_effort='high')),
            ('{"model":"deepseek-v4-flash","reasoning_effort":"medium"}',
             lambda d: d['capability_check'].update(alias_resolved=True)),
            ('{"model":"deepseek-flash","reasoning_effort":"ultra"}',
             lambda d: d['capability_check'].update(unverified_options=[])),
            ('{"model":"deepseek-flash","reasoning_effort":"ultra"}',
             lambda d: d['capability_check'].update(uncertainties=[])),
            ('deepseek-chat', lambda d: d['capability_check'].update(service_verified=True)),
        )
        for raw, change in changes:
            with self.subTest(raw=raw):
                value = self.altered()
                self.change_document(value, self.example_label(raw),
                                     lambda doc: change(doc['data']['model_resolution']['description']))
                self.assertFalse(scenario_passed(value))

    def test_warning_diagnostics_and_config_errors_require_exact_values(self):
        for raw in ('deepseek-chat', 'deepseek-future-2099',
                    '{"model":"deepseek-v4-flash","reasoning_effort":"medium"}',
                    '{"model":"deepseek-flash","reasoning_effort":"ultra"}'):
            with self.subTest(raw=raw):
                value = self.altered()
                self.change_document(value, self.example_label(raw), lambda doc:
                    doc['data']['model_resolution']['diagnostics'][0].update(message='guessed'))
                self.assertFalse(scenario_passed(value))
        for label in ('config-wrong-policy', 'config-wrong-type', 'config-unknown-setting'):
            error = json.loads(self.row(self.observed, label)['stderr'])['error']
            resolution = error['details']['model_resolution']
            self.assertEqual((resolution['status'], resolution['reason']),
                             ('plugin_error', 'invalid_provider_config'))
            self.assertIsNone(resolution['description'])

    def test_strict_rejections_cannot_be_rewritten_as_descriptive_success(self):
        labels = [row['label'] for row in self.observed['commands']
                  if row['exit_code'] == 2 and row['label'].startswith(
                      ('standalone-', 'author-', 'config-'))]
        self.assertTrue(labels)
        # Exercise each kind without repeatedly rechecking identical envelopes.
        selected = [next(label for label in labels if label.startswith(prefix))
                    for prefix in ('standalone-', 'author-', 'config-')]
        for label in selected:
            with self.subTest(label=label):
                value = self.altered()
                row = self.row(value, label)
                original = json.loads(row['stderr'])
                rewritten = {'schema_version': 1, 'command': original['command'], 'ok': True,
                             'exit_code': 0, 'data': original['error'].get('details', {})}
                row.update(expected=0, exit_code=0, stderr='',
                           stdout=json.dumps(rewritten, ensure_ascii=True, indent=2) + '\n')
                self.assertFalse(scenario_passed(value))

    def test_all_returned_json_values_reject_bool_integer_aliasing_and_nonfinite_numbers(self):
        for change in (
            lambda r: r['plugin'].update(api_version=True),
            lambda r: r['description']['capability_check'].update(service_verified=0),
            lambda r: r['provenance']['worker'].update(returncode=False),
            lambda r: r['provenance']['worker']['stdout'].update(retained_bytes=False),
            lambda r: r['description']['capability_check'].update(service_verified=float('nan')),
        ):
            value = self.altered()
            self.change_document(value, 'standalone-bare',
                                 lambda doc: change(doc['data']['model_resolution']))
            self.assertFalse(scenario_passed(value))
        value = self.altered()
        row = self.row(value)
        # Retain otherwise-valid data so json.loads alone would hide the defect.
        row['stdout'] = '{"schema_version":1,' + row['stdout'].lstrip()[1:]
        self.assertFalse(scenario_passed(value))

    def test_artifact_configuration_and_selected_candidate_provenance_must_agree(self):
        for change in (
            lambda p: p['artifact']['files'][0].update(sha256='0' * 64),
            lambda p: p['authorization'].update(artifact_fingerprint='0' * 64),
            lambda p: p['selection']['selected']['candidate'].update(candidate_id='foreign'),
            lambda p: p['configuration'].update(provider_settings_fingerprint='0' * 64),
            lambda p: p['runtime'].update(package_directory='/foreign'),
            lambda p: p['runtime'].update(runtime_content_verified=True),
        ):
            value = self.altered()
            self.change_document(value, 'standalone-bare',
                                 lambda doc: change(doc['data']['model_resolution']['provenance']))
            self.assertFalse(scenario_passed(value))

    def test_inspection_cache_cannot_claim_a_new_or_unrelated_execution(self):
        for change in (
            lambda p: p.update(execution_requested=True),
            lambda p: p['invocation'].update(cache_hit=False),
            lambda p: p['invocation'].update(id='foreign'),
            lambda p: p['worker'].update(pid=-1),
        ):
            value = self.altered()
            self.change_document(value, 'resolved-bare', lambda doc:
                change(doc['data']['unit_model']['model_resolution']['provenance']))
            self.assertFalse(scenario_passed(value))

    def test_binding_and_stale_artifact_failures_never_manufacture_execution(self):
        for label, reason in (
            ('external-untrusted', 'provider_untrusted'),
            ('approved-ambiguous', 'provider_ambiguous'),
            ('disabled-bundled', 'provider_disabled'),
            ('external-stale', 'provider_artifact_error'),
            ('external-revoked', 'provider_untrusted'),
        ):
            with self.subTest(label=label):
                row = self.row(self.observed, label)
                resolution = json.loads(row['stdout'])['data']['model_resolution']
                self.assertEqual(resolution['reason'], reason)
                self.assertIsNone(resolution['description'])
                self.assertIsNone(resolution['provenance']['worker'])
                self.assertEqual(row['deepseek_workers'], [])
                value = self.altered()
                self.change_document(value, label, lambda doc:
                    doc['data']['model_resolution']['provenance'].update(execution_requested=True))
                self.assertFalse(scenario_passed(value))
        value = self.altered()
        self.change_document(value, 'external-approved', lambda doc:
            doc['data']['model_resolution']['provenance']['authorization'].update(scope='bundled_installation'))
        self.assertFalse(scenario_passed(value))

    def test_credential_free_offline_host_and_worker_receipts_are_required(self):
        for command in self.observed['commands']:
            for worker in command['deepseek_workers']:
                self.assertEqual(worker['controls'], list(WORKER_CONTROLS))
        for change in (
            lambda r: r['guard'].update(network_blocked=False),
            lambda r: r['guard']['environment_keys'].append('DEEPSEEK_API_KEY'),
            lambda r: r.update(deepseek_workers=[]),
            lambda r: r['deepseek_workers'][0].update(controls=['network']),
            lambda r: r['deepseek_workers'][0].update(token='foreign'),
            lambda r: r['deepseek_workers'][0]['environment_keys'].append('DEEPSEEK_MODEL'),
        ):
            value = self.altered()
            change(self.row(value))
            self.assertFalse(scenario_passed(value))
        value = self.altered()
        value['controls'][0]['attempts'] = []
        self.assertFalse(scenario_passed(value))

    def test_metadata_ordinary_and_readonly_receipts_are_enforced(self):
        rows = [row for row in self.observed['commands'] if row['ordinary'] or row['metadata_only']]
        self.assertTrue(rows)
        self.assertTrue(all(row['provider_free_verified'] and not row['deepseek_workers'] for row in rows))
        value = self.altered()
        self.row(value, 'bundled-inventory')['deepseek_workers'] = self.row(value)['deepseek_workers']
        self.assertFalse(scenario_passed(value))
        value = self.altered()
        self.row(value)['readonly_preserved'] = False
        self.assertFalse(scenario_passed(value))
        value = self.altered()
        value['guard_removed'] = False
        self.assertFalse(scenario_passed(value))

    def test_command_plan_and_complete_corpus_cannot_be_satisfied_by_missing_receipts(self):
        for change in (
            lambda r: r['commands'].pop(),
            lambda r: r['commands'].__setitem__(1, copy.deepcopy(r['commands'][0])),
            lambda r: r['checks'].pop(),
            lambda r: r['example_ids'].reverse(),
            lambda r: r['corpus'].pop(),
            lambda r: r['probes'][0].update(stdout='{}\n'),
        ):
            value = self.altered()
            change(value)
            self.assertFalse(scenario_passed(value))

    def test_persisting_incomplete_receipts_never_leaves_a_success_claim(self):
        report = self.altered()
        report['commands'].pop()
        saved = []
        workflow = SimpleNamespace(report=report, save=lambda: saved.append(copy.deepcopy(report)))
        with self.assertRaisesRegex(ValueError, 'incomplete DeepSeek scenario receipts'):
            validate_completed_report(workflow)
        self.assertEqual(len(saved), 1)
        self.assertFalse(saved[0]['passed'])
        self.assertEqual(saved[0]['status'], 'failed')

    def test_a_valid_memory_report_cannot_hide_incomplete_persisted_output(self):
        report = self.altered()
        stale = self.altered()
        stale['commands'].pop()
        stale.update(passed=False, status='running', guard_removed=False)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'scenario.json'
            saved = []

            def save():
                saved.append(copy.deepcopy(report))
                path.write_text(json.dumps(stale if len(saved) == 1 else report, ensure_ascii=True) + '\n')

            workflow = SimpleNamespace(report=report, report_path=path, save=save)
            with self.assertRaisesRegex(ValueError, 'persisted DeepSeek scenario differs'):
                validate_completed_report(workflow)
            self.assertEqual(len(saved), 2)
            self.assertFalse(saved[-1]['passed'])
            self.assertFalse(json.loads(path.read_text())['passed'])

    def test_launch_result_is_bound_to_complete_report_counts_hash_and_runtime(self):
        path = self.output / 'source/scenario.json'
        launch = self.result['runs']['source']
        self.assertEqual(runner.read_qualified_scenario(path, launch, mode='source'), self.observed)
        for field, bad in (
            ('mode', 'wheel'), ('python', '/foreign/python'), ('prefix', '/foreign'),
            ('source_imports_absent', True), ('wrapper_reused', True),
            ('direct_cases', 395), ('worker_cases', 368), ('worker_attempts', 737),
            ('scenario_sha256', '0' * 64), ('passed', 1),
        ):
            with self.subTest(field=field):
                changed = copy.deepcopy(launch)
                changed[field] = bad
                with self.assertRaisesRegex(ValueError, 'disagrees with launch result: ' + field):
                    runner.read_qualified_scenario(path, changed, mode='source')
        with tempfile.TemporaryDirectory() as folder:
            stale_path = Path(folder) / 'scenario.json'
            stale = self.altered()
            stale['commands'].pop()
            stale_path.write_text(json.dumps(stale, ensure_ascii=True) + '\n')
            with self.assertRaisesRegex(ValueError, 'incomplete persisted DeepSeek scenario'):
                runner.read_qualified_scenario(stale_path, launch)


    def test_source_receipts_cannot_be_relabelled_as_wrapper_or_wheel(self):
        path = self.output / 'source/scenario.json'
        for mode in ('wrapper', 'wheel'):
            with self.subTest(requested=mode):
                launch = copy.deepcopy(self.result['runs']['source'])
                # Keep every existing mode/summary comparison coherent. The
                # original source setup receipts still cannot establish an
                # actual wrapper bootstrap or isolated wheel installation.
                launch.update(mode=mode, source_imports_absent=mode == 'wheel',
                              wrapper_reused=True if mode == 'wrapper' else None)
                with self.assertRaisesRegex(ValueError, 'setup steps do not establish requested ' + mode):
                    runner.read_qualified_scenario(path, launch, mode=mode)

    def test_launch_setup_requires_persisted_commands_and_exercised_controls(self):
        source = self.output / 'source'
        launch = copy.deepcopy(self.result['runs']['source'])
        launch['setup_commands'][0]['exit_code'] = 0
        with self.assertRaisesRegex(ValueError, 'persisted setup commands disagree'):
            runner.read_qualified_scenario(source / 'scenario.json', launch, mode='source')
        changes = (
            ('required outcome', lambda r: r.update(exit_code=0, expected=0)),
            ('setup guard', lambda r: r['guard'].update(active=False)),
            ('control was not exercised', lambda r: r.update(attempts=[])),
            ('source runtime', lambda r: r['argv'].__setitem__(0, '/foreign/python')),
            ('malformed setup', lambda r: r.pop('pid')),
            ('malformed setup', lambda r: r['attempts'].__setitem__(0, None)),
        )
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'scenario.json'
            path.write_bytes((source / 'scenario.json').read_bytes())
            for message, change in changes:
                with self.subTest(message=message):
                    launch = copy.deepcopy(self.result['runs']['source'])
                    change(launch['setup_commands'][0])
                    path.with_name('setup-commands.json').write_text(json.dumps(launch['setup_commands']))
                    with self.assertRaisesRegex(ValueError, message):
                        runner.read_qualified_scenario(path, launch, mode='source')

    def test_launch_reader_checks_the_actual_command_control_and_probe_argv(self):
        source = self.output / 'source'
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'scenario.json'
            path.with_name('setup-commands.json').write_bytes((source / 'setup-commands.json').read_bytes())
            for collection in ('commands', 'controls', 'probes'):
                with self.subTest(collection=collection):
                    report = self.altered()
                    report[collection][0]['argv'][0] = '/foreign/python'
                    # All returned semantic values and worker observations are
                    # still valid; only the recorded launcher has changed.
                    self.assertTrue(scenario_passed(report))
                    path.write_text(json.dumps(report, ensure_ascii=True) + '\n')
                    launch = copy.deepcopy(self.result['runs']['source'])
                    launch['scenario_sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
                    with self.assertRaisesRegex(ValueError, 'argv does not use the requested launcher'):
                        runner.read_qualified_scenario(path, launch, mode='source')


class DeepSeekCLILauncherTests(unittest.TestCase):
    def test_fresh_and_reused_wrapper_run_complete_corpus_without_vendor_sdks(self):
        with tempfile.TemporaryDirectory(prefix='qt DeepSeek wrapper evidence ') as folder:
            output = Path(folder) / 'evidence'
            result = runner.verify(output, mode='wrapper', root=SOURCE)
            self.assertTrue(result['passed'], result.get('traceback', result))
            run = result['runs']['wrapper']
            self.assertTrue(run['wrapper_reused'])
            self.assertEqual((run['direct_cases'], run['worker_cases'], run['worker_attempts']),
                             (396, 369, 738))
            self.assertFalse(any(run['vendor_sdk_present'].values()))
            self.assertEqual([row['label'] for row in run['setup_commands']],
                             ['network-control', 'fresh-wrapper', 'reused-wrapper'])
            # verify() has removed its temporary source/environment. Receipt
            # review must still work using the delivered observations alone.
            scenario = runner.read_qualified_scenario(output / 'wrapper/scenario.json', run, mode='wrapper')
            # Guards observe canonical prefixes; the run records the requested spelling.
            self.assertTrue(all(same_location(row['guard']['prefix'], run['prefix']) for row in scenario['commands']))
            self.assertEqual(Path(run['prefix']).name, '.venv')

    def test_isolated_sdist_built_wheel_runs_complete_corpus_without_source_imports(self):
        with tempfile.TemporaryDirectory(prefix='qt DeepSeek wheel evidence ') as folder:
            output = Path(folder) / 'evidence'
            result = runner.verify(output, mode='wheel', root=SOURCE)
            self.assertTrue(result['passed'], result.get('traceback', result))
            run = result['runs']['wheel']
            self.assertEqual((run['direct_cases'], run['worker_cases'], run['worker_attempts']),
                             (396, 369, 738))
            self.assertTrue(run['artifacts']['built_from_verified_sdist'])
            self.assertTrue(run['source_imports_absent'])
            self.assertFalse(any(run['vendor_sdk_present'].values()))
            path = output / 'wheel/scenario.json'
            scenario = runner.read_qualified_scenario(path, run, mode='wheel')
            self.assertTrue(within(run['package'], run['prefix']))
            self.assertTrue(all(row['argv'][0] == str(Path(run['prefix']) / 'bin/queuetie')
                                for row in scenario['commands']))
            # A direct corpus may import its external test oracle, but it must
            # never gain a path from which source queuetie can be imported.
            probe = scenario['probes'][0]
            probe['result']['sys_path'].append(str(SOURCE / 'src'))
            probe['stdout'] = json.dumps(probe['result'], ensure_ascii=True) + '\n'
            self.assertTrue(scenario_passed(scenario))
            path.write_text(json.dumps(scenario, ensure_ascii=True) + '\n')
            launch = copy.deepcopy(run)
            launch['scenario_sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
            with self.assertRaisesRegex(ValueError, 'source-package import path'):
                runner.read_qualified_scenario(path, launch, mode='wheel')

    def test_existing_evidence_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / 'evidence'
            output.mkdir()
            sentinel = output / 'original'
            sentinel.write_text('unchanged')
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
