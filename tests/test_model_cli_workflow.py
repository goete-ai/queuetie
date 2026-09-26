"""16.08 focused regressions: full commands, real workers, captured file invariants."""
from __future__ import annotations
from contextlib import contextmanager
import os
from pathlib import Path
import sys
import tempfile
import unittest

from model_cli_workflow_support import Workflow, PROVIDER, RAW, offline_environment, snapshot

SOURCE=Path(__file__).resolve().parents[1]


class ModelCLIWorkflowCommandTests(unittest.TestCase):
    @contextmanager
    def fixture(self, *, initialized=True):
        with tempfile.TemporaryDirectory(prefix='qt integrated regression ') as directory:
            w=Workflow([sys.executable,'-B','-m','queuetie'],Path(directory)/'scenario',
                env=dict(os.environ,PYTHONPATH=str(SOURCE/'src')))
            try:
                if initialized:w.run('init',ordinary=True)
                yield w
            finally:
                w.close()

    def test_standalone_strict_missing_ignores_invalid_cwd_config_and_creates_no_tracker(self):
        with self.fixture(initialized=False) as w:
            (w.cwd/'queuetie.toml').write_text('broken config !')
            before=snapshot(w.root)
            error=w.run('model','describe','--provider',PROVIDER,'--spec',RAW,'--strict',
                project=False,expected=2,readonly=True)
            self.assertEqual(error['code'],'model_validation_failed')
            self.assertEqual(error['details']['model_resolution']['reason'],'provider_missing')
            self.assertFalse((w.project/'task-state.json').exists())
            self.assertFalse((w.home/'state').exists())
            self.assertFalse(w.worker_events())

    def test_invalid_utf8_is_rejected_before_provider_work_or_automatic_id_reservation(self):
        with self.fixture() as w:
            before=w.tracker()
            result=w.run('add','--title','Never allocated','--model-provider',PROVIDER,
                '--model-spec-file','-','--model-validation','required',raw=b'\xff',expected=2,ordinary=True)
            self.assertEqual(result['code'],'invalid_data')
            self.assertEqual(before,w.tracker())
            self.assertEqual(w.run('add','--title','First valid task',ordinary=True)['task'],'01.01')

    def test_empty_nul_and_oversize_inputs_fail_without_partial_capture_or_discovery(self):
        with self.fixture() as w:
            before=w.tracker()
            for raw in (b' \r\n',b'x\x00y',b'x'*16385):
                with self.subTest(raw_length=len(raw)):
                    error=w.run('add','--title','Invalid input','--model-provider',PROVIDER,
                        '--model-spec-file','-','--model-validation','required',raw=raw,expected=2,ordinary=True)
                    self.assertEqual(error['code'],'invalid_data')
                    self.assertEqual(before,w.tracker())

    def test_required_invalid_batch_retains_all_results_and_publishes_no_title_or_pair(self):
        with self.fixture() as w:
            for ident in ('01.01','01.02'):
                w.run('add',ident,'--title','Original',ordinary=True)
            w.approve(); before=w.tracker()
            error=w.run('edit','01.01','--also','01.02','--title','Unpublished',
                '--model-provider',PROVIDER,'--model-spec','invalid','--model-validation','required',expected=2)
            self.assertEqual(error['code'],'model_validation_failed')
            report=error['details']['model_validation']
            self.assertFalse(report['accepted'])
            self.assertEqual(report['results'][0]['tasks'],['01.01','01.02'])
            self.assertEqual(report['results'][0]['model_resolution']['status'],'invalid')
            self.assertEqual(before,w.tracker())

    def test_required_revalidation_of_identical_pair_is_byte_mode_and_mtime_noop(self):
        with self.fixture() as w:
            w.approve()
            w.run('add','01.01','--title','Stored','--model-provider',PROVIDER,'--model-spec',RAW)
            before=w.tracker()
            result=w.run('edit','01.01','--model-provider',PROVIDER,'--model-spec-file','-',
                '--model-validation','required',raw=RAW.encode())
            self.assertEqual(result['model_override'],dict(provider=PROVIDER,spec=RAW))
            self.assertEqual(result['model_validation']['results'][0]['model_resolution']['status'],'valid')
            self.assertEqual(before,w.tracker())

    def test_plugin_crash_remains_inspection_data_and_does_not_corrupt_error_streams(self):
        with self.fixture(initialized=False) as w:
            w.approve()
            result=w.run('model','describe','--provider',PROVIDER,'--spec','crash',readonly=True)
            self.assertEqual(result['model_resolution']['status'],'plugin_error')
            error=w.run('model','describe','--provider',PROVIDER,'--spec','crash','--strict',expected=2,readonly=True)
            self.assertEqual(error['code'],'model_validation_failed')
            self.assertEqual(error['details']['model_resolution']['status'],'plugin_error')
            self.assertFalse((w.project/'TASKS.md').exists())

    def test_skip_and_raw_inspection_do_not_certify_the_request_as_valid(self):
        with self.fixture() as w:
            result=w.run('add','01.01','--title','Opaque','--model-provider','absent','--model-spec',RAW,
                '--model-validation','skip',ordinary=True)
            self.assertEqual(result['model_validation']['results'][0]['model_resolution']['status'],'unchecked')
            raw=w.run('status','01.01',ordinary=True,readonly=True)
            self.assertNotIn('model_resolution',raw)
            error=w.run('check','--strict-models',expected=2,readonly=True)
            self.assertEqual(error['details']['check']['model_check']['counts']['errors'],1)
            self.assertEqual(raw,w.run('status','01.01',ordinary=True))
            self.assertFalse(w.worker_events())

    def test_clear_is_provider_free_and_repeated_clear_does_not_rewrite(self):
        with self.fixture() as w:
            w.run('add','01.01','--title','Old request','--model-provider',PROVIDER,'--model-spec','invalid',
                '--model-validation','skip',ordinary=True)
            w.plugin.write_text('raise RuntimeError("must not execute")')
            w.run('edit','01.01','--clear-model',ordinary=True)
            before=w.tracker()
            w.run('edit','01.01','--clear-model',ordinary=True)
            self.assertEqual(before,w.tracker())
            self.assertFalse(w.worker_events())

    def test_live_repair_does_not_hide_completed_invalid_archived_requests(self):
        with self.fixture() as w:
            w.run('add','01.01','--title','Historical request','--model-provider',PROVIDER,'--model-spec','invalid',
                '--model-validation','skip',ordinary=True)
            w.run('done','01.01','--message','External completion.',ordinary=True)
            w.run('remove','01.01','--allow-done',ordinary=True)
            w.approve()
            before=w.tracker()
            live=w.run('check','--strict-models',readonly=True)
            self.assertEqual(live['model_check']['counts']['tasks'],0)
            archived=w.run('check','--strict-models','--model-scope','archived',expected=2,readonly=True)
            check=archived['details']['check']['model_check']
            self.assertEqual(check['counts']['archived_completed'],1)
            self.assertEqual(check['tasks'][0]['model_resolution']['status'],'invalid')
            self.assertEqual(before,w.tracker())

    def test_bad_user_configuration_affects_resolution_but_not_raw_tracking(self):
        with self.fixture() as w:
            w.run('add','01.01','--title','Raw request','--model-provider',PROVIDER,'--model-spec',RAW,
                '--model-validation','skip',ordinary=True)
            w.user_config.write_text('malformed user configuration !')
            before=w.tracker()
            raw=w.run('status','01.01',ordinary=True,readonly=True)
            resolved=w.run('status','01.01','--resolve-model',readonly=True)
            self.assertEqual(resolved['model_override'],raw['model_override'])
            self.assertEqual(resolved['model_resolution']['status'],'plugin_error')
            w.run('check','--generated','--strict-evidence',ordinary=True,readonly=True)
            self.assertEqual(before,w.tracker())
            self.assertFalse(w.worker_events())

    def test_usage_errors_do_not_read_stdin_start_workers_or_change_selection(self):
        with self.fixture() as w:
            w.run('add','01.01','--title','First',ordinary=True)
            before=w.tracker()
            cases=(('edit','01.01','--model-provider',PROVIDER),
                ('model','describe','--provider',PROVIDER,'--spec','x','--spec-file','-'),
                ('next','--id','--resolve-model'))
            for args in cases:
                with self.subTest(args=args):
                    self.assertEqual(w.run(*args,expected=2,ordinary=True)['code'],'invalid_arguments')
                    self.assertEqual(before,w.tracker())

    def test_unit_policy_checks_exact_pairs_without_provider_code(self):
        with self.fixture() as w:
            for ident,spec in [('01.01','raw'),('01.02',' raw ')]:
                w.run('add',ident,'--title','Member','--unit','joint','--model-provider',PROVIDER,
                    '--model-spec',spec,'--model-validation','skip',ordinary=True)
            before=w.tracker()
            error=w.run('check','--single-model-units',expected=2,ordinary=True,readonly=True)
            check=error['details']['check']['model_check']
            self.assertEqual(check['counts']['errors'],1)
            self.assertEqual(check['tasks'],[])
            self.assertEqual(before,w.tracker())
            self.assertFalse(w.worker_events())


class ModelCLIWorkflowEnvironmentTests(unittest.TestCase):
    def test_only_explicit_safe_environment_names_are_forwarded(self):
        result=offline_environment(dict(PATH='/bin',PYTHONPATH='/source',QUEUETIE_PYTHON='/python',
            OPENAI_API_KEY='not-a-credential',ANTHROPIC_API_KEY='not-a-credential',AWS_SECRET_ACCESS_KEY='not-a-credential',
            RANDOM_PROVIDER_TOKEN='not-a-credential',HTTP_PROXY='bad',PIP_INDEX_URL='bad',BASH_ENV='bad',
            PYTHONSTARTUP='bad',VIRTUAL_ENV='bad',QUEUETIE_VENV='bad',QT_WORKFLOW_POLICY='bad'))
        self.assertEqual(result['PIP_NO_INDEX'],'1')
        self.assertEqual(result['PIP_CONFIG_FILE'],os.devnull)
        self.assertEqual(result['PYTHONPATH'],'/source')
        self.assertEqual(result['QUEUETIE_PYTHON'],'/python')
        for name in ('OPENAI_API_KEY','ANTHROPIC_API_KEY','AWS_SECRET_ACCESS_KEY','RANDOM_PROVIDER_TOKEN',
                     'HTTP_PROXY','PIP_INDEX_URL','BASH_ENV','PYTHONSTARTUP','VIRTUAL_ENV','QUEUETIE_VENV','QT_WORKFLOW_POLICY'):
            self.assertNotIn(name,result)

    def test_existing_startup_hook_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);startup=root/'startup';startup.mkdir()
            hook=startup/'sitecustomize.py';hook.write_text('original')
            with self.assertRaises(ValueError):
                Workflow(['unused'],root/'scenario',startup_directory=startup)
            self.assertEqual(hook.read_text(),'original')

    def test_existing_evidence_is_not_overwritten_or_left_with_a_new_hook(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);startup=root/'startup';startup.mkdir()
            report=root/'report.json';report.write_text('original')
            with self.assertRaises(ValueError):
                Workflow(['unused'],root/'scenario',startup_directory=startup,report_path=report)
            self.assertEqual(report.read_text(),'original')
            self.assertFalse((startup/'sitecustomize.py').exists())
