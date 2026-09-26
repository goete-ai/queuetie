"""Frozen 16.06 wire shapes, origin-typed failures and shared stream semantics."""
from __future__ import annotations

from contextlib import redirect_stdout, redirect_stderr
from copy import deepcopy
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from queuetie import model_describe, provider_admin  # load adapters before patching their shared writer
from queuetie.cli import main
from queuetie.configuration_schema import ProviderConfigurationError
from queuetie.contract import (error_exit_code, failure, flush_output, success, write_json)
from queuetie.errors import ERROR_CODES, TaskError
from queuetie.operations import initialize, add_task, done_task
from queuetie.provider_api import Diagnostic
from queuetie.provider_artifacts import ArtifactError
from queuetie.provider_conformance import ConformanceInputError
from queuetie.provider_json import ResultBoundaryError
from queuetie.provider_registry import RegistryInputError, ProviderSelectionError
from queuetie.provider_results import ModelResolution, OUTCOME_REASONS
from queuetie.provider_trust import ProviderTrustError
from queuetie.removal import remove_tasks
from model_cli_contract_scenario import document, snapshot

FIXTURE = json.loads((Path(__file__).parent/'fixtures/model-cli-contract-v1.json').read_text())


class ModelCLIContractTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='qt CLI contract ')
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name); self.base.chmod(0o700)
        self.root = self.base/'project'; self.root.mkdir(mode=0o700)
        self.home = self.base/'home'; self.home.mkdir(mode=0o700)
        env = patch.dict(os.environ, {'HOME':str(self.home), 'XDG_CONFIG_HOME':str(self.home/'config'),
                                     'XDG_STATE_HOME':str(self.home/'state')})
        env.start(); self.addCleanup(env.stop)
        initialize(self.root)
        path = self.root/'queuetie.toml'
        path.write_text(path.read_text()+'\n[providers]\nauthoring_policy="skip"\n'
                        '[providers.discovery]\ninclude_user=false\ninclude_entry_points=false\n')

    def call(self, *args, code=0, command=None, root=True):
        argv = (['--root',str(self.root)] if root else []) + list(args) + ['--json']
        with redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err:
            try: actual = main(argv)
            except SystemExit as e: actual = e.code
        self.assertEqual(actual, code, out.getvalue()+err.getvalue())
        return document(out.getvalue().encode(), err.getvalue().encode(), code=code,
                        command=command if command is not None else args[0])

    def assert_fields(self, data, view):
        self.assertTrue(set(FIXTURE['fields'][view]) <= set(data), (view,data))

    def model(self, status, reason):
        from queuetie.provider_contract import PluginIdentity
        data = ModelResolution(model_override={'provider':'missing','spec':'raw\r\n雪\x1b[31m'},
            status=status, reason=reason,
            plugin=PluginIdentity(1,'missing','1.0','missing.v1') if status == 'invalid' else None,
            diagnostics=(Diagnostic('same_message','interrupted invalid successful denied',
                                   'error' if status in {'invalid','plugin_error'} else 'warning'),)
                if status not in {'not_applicable','unchecked'} else ()).to_dict()
        data['model_resolution']['provenance'] = {'schema_version':1,'execution_requested':False}
        return data

    def test_envelope_and_error_code_snapshot(self):
        self.assertEqual(set(FIXTURE['error_codes']), ERROR_CODES)
        self.assertEqual(set(success('model',{})), set(FIXTURE['fields']['success']))
        for code in ERROR_CODES:
            e = TaskError('unrelated words 雪\x1b[31m',code=code,details={'kept':[1,None]})
            data = failure('providers',e,exit_code=error_exit_code(e))
            self.assertEqual(set(data),set(FIXTURE['fields']['failure']))
            self.assertEqual(set(data['error']),set(FIXTURE['fields']['error']))
            self.assertEqual(data['error']['code'],code)
            self.assertEqual(data['error']['details'],{'kept':[1,None]})

    def test_resolution_status_reason_vocabulary_snapshot(self):
        self.assertEqual({key:set(value) for key,value in FIXTURE['resolution_reasons'].items()}, dict(OUTCOME_REASONS))

    def test_json_writer_is_lossless_ascii_with_one_final_newline(self):
        value = {'raw':'\ufeff雪\r\n\t\x00\x1b[31m\x85\u202e\u2028', 'empty':None}
        stream = io.StringIO(); write_json(value,stream=stream)
        raw = stream.getvalue()
        self.assertEqual(json.loads(raw),value)
        self.assertTrue(raw.endswith('\n')); self.assertFalse(raw.endswith('\n\n'))
        self.assertTrue(raw.isascii()); self.assertNotIn('\x1b',raw)

    def test_model_and_task_inspection_share_the_same_pair_and_resolution_fields(self):
        pair = {'provider':'missing','spec':'exact\r\n雪'}
        add_task(self.root,'01.01',title='Requested',model_override=pair)
        task = self.call('status','01.01','--resolve-model')
        model = self.call('model','describe','--provider','missing','--spec',pair['spec'])
        for value in (task,model):
            self.assert_fields(value,'model')
            self.assert_fields(value['model_resolution'],'model_resolution')
            self.assertEqual(value['model_override'],pair)
            self.assertEqual(value['model_resolution']['status'],'unvalidated')
        for key in FIXTURE['fields']['model_resolution']:
            if key != 'provenance': self.assertEqual(task['model_resolution'][key],model['model_resolution'][key])

    def test_absent_request_stays_null_and_successful(self):
        add_task(self.root,'01.01',title='Delegating')
        result = self.call('status','01.01','--resolve-model')
        self.assertIsNone(result['model_override'])
        self.assertEqual(result['model_resolution']['status'],'not_applicable')
        self.assertIsNone(result['model_resolution']['provenance'])

    def test_raw_inspection_does_not_add_resolution_fields(self):
        add_task(self.root,'01.01',title='Raw',model_override={'provider':'missing','spec':'opaque'})
        row = self.call('status','01.01')
        self.assertNotIn('model_resolution',row)
        self.assertNotIn('model_validation',row)

    def test_all_unsuccessful_standalone_outcomes_are_data_until_required(self):
        pairs = [('unvalidated','provider_missing'),('unvalidated','provider_disabled'),
                 ('unvalidated','provider_untrusted'),('invalid','invalid_model_spec'),
                 ('plugin_error','plugin_exception'),('plugin_error','invalid_provider_config'),
                 ('plugin_error','worker_cancelled'),('plugin_error','provider_trust_error')]
        for status,reason in pairs:
            with self.subTest(status=status,reason=reason):
                result = self.model(status,reason)
                with patch('queuetie.model_describe.describe',return_value=deepcopy(result)):
                    self.assertEqual(self.call('model','describe','--provider','missing','--spec','ignored'),result)
                    error = self.call('model','describe','--provider','missing','--spec','ignored','--strict',code=2)
                self.assertEqual(error['code'],'model_validation_failed')
                self.assertEqual(error['details'],dict(result,required_status='valid'))

    def test_warning_and_error_words_in_valid_result_do_not_change_exit(self):
        # Build a genuinely valid local plugin result through the actual SDK.
        from queuetie.provider_contract import PluginIdentity
        data = ModelResolution(model_override={'provider':'missing','spec':'raw'},status='valid',
            plugin=PluginIdentity(1,'missing','1.0','missing.v1'),description={'raw':'raw'},
            diagnostics=(Diagnostic('notice','interrupted invalid denied','warning'),)).to_dict()
        data['model_resolution']['provenance'] = None
        with patch('queuetie.model_describe.describe',return_value=data):
            self.assertEqual(self.call('model','describe','--provider','missing','--spec','raw','--strict'),data)

    def test_required_authoring_error_retains_whole_batch_and_publishes_nothing(self):
        for ident in ('01.01','01.02'): add_task(self.root,ident,title=ident)
        before = snapshot(self.base)
        error = self.call('edit','01.01','--also','01.02','--model-provider','missing',
                          '--model-spec','raw\r\n雪','--model-validation','required',code=2)
        self.assertEqual(error['code'],'model_validation_failed')
        self.assertEqual(error['details']['publication'],'not-started')
        report = error['details']['model_validation']
        self.assert_fields(report,'model_validation')
        self.assertFalse(report['accepted']); self.assertEqual(report['policy'],'required')
        self.assertEqual(report['results'][0]['tasks'],['01.01','01.02'])
        self.assertEqual(report['results'][0]['model_override'],{'provider':'missing','spec':'raw\r\n雪'})
        self.assertEqual(snapshot(self.base),before)

    def test_model_check_error_contains_all_live_completed_and_archived_results(self):
        for ident in ('01.01','01.02','01.03'):
            add_task(self.root,ident,title=ident,model_override={'provider':'missing','spec':ident})
        done_task(self.root,'01.02',message='Outside execution evidence.')
        remove_tasks(self.root,['01.03'])
        before = snapshot(self.base)
        error = self.call('check','--strict-models','--model-scope','all',code=2)
        self.assertEqual(error['code'],'model_validation_failed')
        report = error['details']['check']['model_check']; self.assert_fields(report,'model_check')
        self.assertEqual(report['counts']['tasks'],3); self.assertEqual(report['counts']['errors'],3)
        self.assertEqual([r['task'] for r in report['tasks']],['01.01','01.02','01.03'])
        self.assertEqual([r['scope'] for r in report['tasks']],['live','live','archived'])
        self.assertTrue(report['tasks'][1]['complete'])
        self.assertEqual(len(report['issues']),3)
        self.assertEqual(snapshot(self.base),before)

    def test_non_strict_model_check_warning_is_success_not_an_error_document(self):
        add_task(self.root,'01.01',title='Unvalidated',model_override={'provider':'missing','spec':'raw'})
        report = self.call('check','--models')['model_check']
        self.assertEqual(report['result'],'ok')
        self.assertEqual(report['counts']['warnings'],1); self.assertEqual(report['counts']['errors'],0)

    def test_provider_metadata_success_fields_and_action_identity(self):
        for args,operation in [(('providers','list'),'list'),(('providers','show','missing'),'show')]:
            data = self.call(*args)
            self.assert_fields(data,'provider_metadata')
            self.assertEqual(data['operation'],operation); self.assertTrue(data['metadata_only'])

    def test_provider_typed_failures_ignore_exception_english(self):
        cases = [(ProviderConfigurationError('unknown_fields'),'provider_configuration_failed','unknown_fields'),
                 (ProviderConfigurationError('configuration_changed',conflict=True),'conflict','configuration_changed'),
                 (ProviderTrustError('unsafe_trust_store'),'provider_trust_failed','unsafe_trust_store'),
                 (ArtifactError('artifact_changed'),'provider_artifact_failed','artifact_changed'),
                 (RegistryInputError('invalid_binding','irrelevant'),'provider_configuration_failed','invalid_binding'),
                 (ConformanceInputError('suite_fields'),'invalid_data','suite_fields'),
                 (ResultBoundaryError('json_too_large','irrelevant'),'invalid_data','json_too_large')]
        for error,code,reason in cases:
            with self.subTest(code=code,reason=reason):
                error.args = ('interrupt successful usage deny trust plugin 雪\x1b[31m',)
                with patch('queuetie.provider_admin._operate',side_effect=error):
                    result = self.call('providers','list',code=2)
                self.assertEqual(result['code'],code)
                self.assertEqual(result['details']['reason'],reason)

    def test_selection_failure_retains_exact_selection_report(self):
        report = {'provider':'missing','reason':'provider_missing','selected':None,
                  'candidates':[], 'extra':{'details':['retained']}}
        error = ProviderSelectionError(report); error.args=('permission denied interrupted',)
        with patch('queuetie.provider_admin._operate',side_effect=error):
            result = self.call('providers','show','missing','--load',code=2)
        self.assertEqual(result['code'],'provider_selection_failed')
        self.assertEqual(result['details']['selection'],report)

    def test_explicit_provider_load_and_check_failures_keep_full_reports(self):
        for action,extra in [('show',('--load',)),('check',())]:
            data = {'passed':False,'inspection':{'status':'plugin_error','reason':'plugin_exception'},
                    'worker':{'stdout':{'bytes':123}}, 'complete_detail':{'all':[1,2]}}
            with self.subTest(action=action),patch('queuetie.provider_admin.ProviderAdministration.load',return_value=data):
                result = self.call('providers',action,'missing',*extra,code=2)
            self.assertEqual(result['code'],'provider_plugin_failed')
            self.assertEqual(result['details']['report'],dict(data,operation=action))
            self.assertEqual(result['details']['reason'],'provider_load_failed' if action=='show' else 'provider_check_failed')

    def test_missing_trust_record_is_not_a_plugin_failure(self):
        before = snapshot(self.base)
        result = self.call('providers','revoke','--approval','0'*64,code=2)
        self.assertEqual(result['code'],'provider_trust_failed')
        self.assertEqual(result['details']['reason'],'approval_missing')
        self.assertEqual(snapshot(self.base),before)

    def test_config_codes_are_assigned_at_source_and_freshness_stays_conflict(self):
        for conflict,code in [(False,'provider_configuration_failed'),(True,'conflict')]:
            error = ProviderConfigurationError('a_typed_reason',source='user',conflict=conflict)
            self.assertEqual(error.code,code)
            self.assertEqual(error.details,{'category':'provider_configuration','reason':'a_typed_reason','source':'user'})

    def test_malformed_native_provider_configuration_has_one_error_without_values(self):
        path = self.root/'queuetie.toml'; original = path.read_text()
        path.write_text(original+'\n[providers.settings.missing]\napi_key="SHOULD-NOT-APPEAR"\n')
        for args in [('status',),('check','--models'),('model','describe','--provider','missing','--spec','x'),('providers','list')]:
            with self.subTest(args=args):
                result = self.call(*args,code=2)
                self.assertEqual(result['code'],'provider_configuration_failed')
                self.assertEqual(result['details']['reason'],'prohibited_secret_setting')
                self.assertNotIn('SHOULD-NOT-APPEAR',json.dumps(result))

    def test_usage_leftovers_retain_parser_selected_command(self):
        cases = [('providers','list','--bad'),('providers','show','missing','extra'),
                 ('model','describe','--provider','missing','--spec','providers','--bad'),
                 ('status','--bad'),('check','--models','--bad'),
                 ('add','--title','model','--bad')]
        for args in cases:
            with self.subTest(args=args): self.assertEqual(self.call(*args,code=2)['code'],'invalid_arguments')

    def test_nested_missing_or_unknown_action_has_canonical_top_level_identity(self):
        for args in [('model',),('model','unknown'),('providers',),('providers','unknown')]:
            with self.subTest(args=args): self.assertEqual(self.call(*args,code=2)['code'],'invalid_arguments')

    def test_options_that_look_like_commands_do_not_fabricate_identity(self):
        for argv in [('--root','model','--json'),('--root=providers','unknown','--json')]:
            with self.subTest(argv=argv),redirect_stdout(io.StringIO()) as out,redirect_stderr(io.StringIO()) as err:
                with self.assertRaises(SystemExit) as e: main(list(argv))
            self.assertEqual(e.exception.code,2)
            document(out.getvalue().encode(),err.getvalue().encode(),code=2,command=None)

    def test_invalid_spec_is_input_error_not_required_resolution_failure(self):
        for strict in [(),('--strict',)]:
            result = self.call('model','describe','--provider','missing','--spec','  ',*strict,code=2)
            self.assertEqual(result['code'],'invalid_data')
            self.assertNotIn('model_resolution',result['details'])

    def test_common_expected_exit_code_uses_types_and_codes_not_words(self):
        self.assertEqual(error_exit_code(KeyboardInterrupt()),130)
        self.assertEqual(error_exit_code(TaskError('all good',code='interrupted')),130)
        for error in [TaskError('interrupted'),OSError('interrupted'),ValueError('interrupted')]:
            self.assertEqual(error_exit_code(error),2)

    def test_typed_and_keyboard_interrupts_are_130_on_all_command_adapters(self):
        for target,args in [('queuetie.cli.Tracker',('status',)),
                ('queuetie.model_describe.describe',('model','describe','--provider','missing','--spec','x')),
                ('queuetie.provider_admin._operate',('providers','list')),
                ('queuetie.cli.add_task',('add','--title','test'))]:
            for error in [TaskError('typed cancellation',code='interrupted',details={'kept':True}),KeyboardInterrupt()]:
                with self.subTest(target=target,error=type(error).__name__),patch(target,side_effect=error):
                    result = self.call(*args,code=130)
                self.assertEqual(result['code'],'interrupted')
                if isinstance(error,TaskError): self.assertTrue(result['details']['kept'])

    def test_interruption_before_parser_construction_has_null_identity(self):
        with patch('queuetie.cli.build_parser',side_effect=KeyboardInterrupt),\
                redirect_stdout(io.StringIO()) as out,redirect_stderr(io.StringIO()) as err:
            self.assertEqual(main(['model','--json']),130)
        error = document(out.getvalue().encode(),err.getvalue().encode(),code=130,command=None)
        self.assertEqual(error['code'],'interrupted')

    def test_interruption_during_model_argument_validation_has_model_identity(self):
        with patch('queuetie.model_describe._validate_args',side_effect=KeyboardInterrupt):
            error = self.call('model','describe','--provider','missing','--spec','x',code=130)
        self.assertEqual(error['code'],'interrupted')

    def test_interruption_during_provider_argument_validation_has_provider_identity(self):
        with patch('queuetie.provider_admin._validate_args',side_effect=KeyboardInterrupt):
            error = self.call('providers','list',code=130)
        self.assertEqual(error['code'],'interrupted')

    def test_closed_pipe_during_early_interrupt_reporting_is_quiet(self):
        with patch('queuetie.cli.build_parser',side_effect=KeyboardInterrupt),\
                patch('queuetie.contract.write_json',side_effect=BrokenPipeError),\
                redirect_stdout(io.StringIO()) as out,redirect_stderr(io.StringIO()) as err:
            self.assertEqual(main(['model','--json']),0)
        self.assertEqual(out.getvalue()+err.getvalue(),'')

    def test_words_in_a_noninterrupt_task_error_keep_exit_two(self):
        for target,args in [('queuetie.model_describe.describe',('model','describe','--provider','missing','--spec','x')),
                           ('queuetie.provider_admin._operate',('providers','list'))]:
            with patch(target,side_effect=TaskError('interrupted')):
                self.assertEqual(self.call(*args,code=2)['code'],'invalid_data')

    def test_unicode_and_io_are_distinct_on_both_new_adapters(self):
        for target,args in [('queuetie.model_describe.describe',('model','describe','--provider','missing','--spec','x')),
                           ('queuetie.provider_admin._operate',('providers','list'))]:
            for error,code in [(UnicodeError('secret text'),'invalid_data'),(OSError('secret path'),'io_error')]:
                with self.subTest(target=target,code=code),patch(target,side_effect=error):
                    result = self.call(*args,code=2)
                self.assertEqual(result['code'],code); self.assertNotIn('secret',json.dumps(result))

    def test_every_adapter_uses_the_common_success_writer(self):
        for target,args in [('queuetie.cli.write_json',('status',)),
            ('queuetie.model_describe.write_json',('model','describe','--provider','missing','--spec','x')),
            ('queuetie.provider_admin.write_json',('providers','list'))]:
            with self.subTest(target=target),patch(target,wraps=write_json) as writer:
                self.call(*args)
            self.assertEqual(writer.call_count,1)

    def test_every_adapter_uses_the_common_error_writer(self):
        for args in [('status','99.99'),('providers','show','missing','--load'),
                     ('model','describe','--provider','missing','--spec','x','--strict')]:
            with self.subTest(args=args),patch('queuetie.contract.write_json',wraps=write_json) as writer:
                self.call(*args,code=2)
            self.assertEqual(writer.call_count,1)

    def test_broken_success_writes_exit_quietly_for_all_adapters(self):
        for target,args in [('queuetie.cli.write_json',('status',)),
            ('queuetie.model_describe.write_json',('model','describe','--provider','missing','--spec','x')),
            ('queuetie.provider_admin.write_json',('providers','list'))]:
            with self.subTest(target=target),patch(target,side_effect=BrokenPipeError),\
                    redirect_stdout(io.StringIO()) as out,redirect_stderr(io.StringIO()) as err:
                self.assertEqual(main(['--root',str(self.root),*args,'--json']),0)
            self.assertEqual(out.getvalue()+err.getvalue(),'')

    def test_broken_error_writes_exit_quietly_including_parser_errors(self):
        for args in [('status','99.99'),('providers','show','missing','--load'),
                     ('model','describe','--provider','missing','--spec','x','--strict'),('model','--bad')]:
            with self.subTest(args=args),patch('queuetie.contract.write_json',side_effect=BrokenPipeError),\
                    redirect_stdout(io.StringIO()) as out,redirect_stderr(io.StringIO()) as err:
                self.assertEqual(main(['--root',str(self.root),*args,'--json']),0)
            self.assertEqual(out.getvalue()+err.getvalue(),'')

    def test_buffered_parser_stderr_epipe_overrides_pending_systemexit(self):
        class BrokenFlush(io.StringIO):
            def flush(self): raise BrokenPipeError()
        with redirect_stdout(io.StringIO()) as out,redirect_stderr(BrokenFlush()):
            self.assertEqual(main(['model','--bad','--json']),0)
        self.assertEqual(out.getvalue(),'')

    def test_buffered_help_stdout_epipe_is_also_quiet(self):
        class BrokenFlush(io.StringIO):
            def flush(self): raise BrokenPipeError()
        with redirect_stdout(BrokenFlush()),redirect_stderr(io.StringIO()) as err:
            self.assertEqual(main(['model','describe','--help']),0)
        self.assertEqual(err.getvalue(),'')

    def test_nonbroken_argparse_help_and_usage_keep_systemexit_contract(self):
        for argv,code in [(['--help'],0),(['--version'],0),(['model','--bad','--json'],2)]:
            with self.subTest(argv=argv),redirect_stdout(io.StringIO()),redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as e: main(argv)
            self.assertEqual(e.exception.code,code)

    def test_flush_does_not_close_redirected_streams_or_change_sigpipe(self):
        import signal
        before = signal.getsignal(signal.SIGPIPE)
        class BrokenFlush(io.StringIO):
            def flush(self): raise BrokenPipeError()
        out = BrokenFlush(); err = io.StringIO()
        with redirect_stdout(out),redirect_stderr(err): self.assertTrue(flush_output())
        self.assertFalse(out.closed); self.assertFalse(err.closed)
        self.assertEqual(signal.getsignal(signal.SIGPIPE),before)

    def test_human_errors_escape_controls_without_an_alternate_json_format(self):
        error = TaskError('bad \x1b[31m\r\n\u202e',code='provider_plugin_failed')
        with patch('queuetie.provider_admin._operate',side_effect=error),\
                redirect_stdout(io.StringIO()) as out,redirect_stderr(io.StringIO()) as err:
            self.assertEqual(main(['--root',str(self.root),'providers','list']),2)
        self.assertEqual(out.getvalue(),'')
        self.assertNotIn('\x1b',err.getvalue()); self.assertNotIn('\u202e',err.getvalue())
        self.assertEqual(err.getvalue().count('\n'),1)


if __name__ == '__main__': unittest.main()
