"""Finite-corpus conformance uses real discovery, authorization and fresh workers."""
from copy import deepcopy
from pathlib import Path
import json
import os
import tempfile
import unittest
from unittest.mock import patch

from queuetie.provider_artifacts import capture_artifact
from queuetie.provider_configuration import resolve_provider_configuration
from queuetie.provider_conformance import (ConformanceSuite, ConformanceInputError,
    check_provider, read_suite, main, SUITE_MAX_BYTES)
from queuetie.provider_limits import CancellationToken, WorkerLimits
from queuetie.provider_trust import UserTrustStore, ProviderTrustError

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT/'docs/examples/providers'
SOURCE = '''from queuetie.provider_api import ModelSpecResult, InvalidModelSpecError
class P:
 api_version=1
 provider_id="demo_check"
 plugin_version="1.0.0"
 description_schema="demo_check.model.v1"
 def parse_model_spec(self,raw_spec,*,config):
  if raw_spec=="bad":raise InvalidModelSpecError("bad specification")
  return ModelSpecResult({"raw":raw_spec})
plugin=P()
'''


def corpus():
    return {'schema_version':1,'provider':'demo_check','identity':{
        'api_version':1,'provider_id':'demo_check','plugin_version':'1.0.0','description_schema':'demo_check.model.v1'},
        'cases':[{'id':'positive','spec':'ok','config':{},'expect':{
            'status':'valid','reason':None,'description':{'raw':'ok'},'diagnostics':[]}},
            {'id':'negative','spec':'bad','config':{},'expect':{
            'status':'invalid','reason':'invalid_model_spec','description':None,'diagnostics':[
                {'code':'invalid_model_spec','message':'bad specification','severity':'error'}]}}]}


class ConformanceTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='qt conformance ')
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.root.chmod(0o700)
        self.project=self.root/'project';self.project.mkdir(mode=0o700)
        self.plugins=self.project/'plugins';self.plugins.mkdir(mode=0o700)
        self.file=self.plugins/'demo_check.py';self.file.write_text(SOURCE)
        self.store=UserTrustStore(self.root/'user/state',self.project)
        self.config=resolve_provider_configuration(project_root=self.project,project={
            'discovery':{'directories':['plugins'],'include_user':False,'include_entry_points':False}})

    def artifact(self,provider='demo_check'):
        reg=self.config.registry(self.config.discover())
        return capture_artifact(next(c for c in reg.candidates if c.provider_id==provider),project_root=self.project)

    def authorize(self,provider='demo_check'):
        a=self.artifact(provider);self.store.approve(a);return self.store.authorize(a)

    def check(self,data=None,**kw):
        return check_provider(self.authorize(),ConformanceSuite(data or corpus()),**kw).to_dict()

    def test_real_worker_repeat_positive_negative(self):
        r=self.check();self.assertTrue(r['passed']);self.assertTrue(r['complete'])
        self.assertEqual(r['executed_attempts'],4)
        self.assertEqual(len({x['worker_pid'] for c in r['cases'] for x in c['runs']}),4)

    def test_exact_typed_description_comparison(self):
        self.file.write_text(SOURCE.replace('{"raw":raw_spec}','{"raw":1.0}'))
        data=corpus();data['cases'][0]['expect']['description']={'raw':1}
        r=self.check(data);self.assertFalse(r['passed']);self.assertIn('description',r['cases'][0]['runs'][0]['mismatch_fields'])

    def test_suite_detached_from_caller_and_property(self):
        data=corpus();s=ConformanceSuite(data);data['cases'].clear();s.to_dict()['cases'].clear()
        self.assertEqual(len(s.to_dict()['cases']),2)
        self.assertEqual(s.fingerprint,ConformanceSuite.from_bytes(json.dumps(corpus()).encode()).fingerprint)

    def test_report_detached_and_serializable(self):
        r=check_provider(self.authorize(),ConformanceSuite(corpus()))
        r.to_dict()['cases'].clear();self.assertEqual(len(r.to_dict()['cases']),2)
        self.assertTrue(json.loads(json.dumps(r.to_dict()))['passed'])

    def test_whole_suite_rejected_before_any_execution(self):
        data=corpus();data['cases'][-1]['spec']=' '
        with patch('queuetie.provider_trust.AuthorizedArtifact.execute',side_effect=AssertionError('executed')):
            with self.assertRaises(ConformanceInputError):ConformanceSuite(data)

    def test_requires_both_positive_and_negative(self):
        for status in ('valid','invalid'):
            data=corpus();case=next(c for c in data['cases'] if c['expect']['status']==status)
            data['cases']=[case,dict(case,id='other')]
            with self.subTest(status=status),self.assertRaises(ConformanceInputError):ConformanceSuite(data)

    def test_arbitrary_plugin_failures_cannot_be_expected_passes(self):
        for reason in ('worker_timeout','plugin_exception','invalid_plugin_result','provider_untrusted'):
            data=corpus();data['cases'][1]['expect'].update(status='plugin_error',reason=reason)
            with self.subTest(reason=reason),self.assertRaises(ConformanceInputError):ConformanceSuite(data)

    def test_duplicate_unknown_and_missing_suite_fields(self):
        for mutate in (lambda d:d.update(extra=1),lambda d:d.pop('provider'),
                       lambda d:d['cases'][1].update(id='positive'),lambda d:d['cases'][0].update(extra=1)):
            data=corpus();mutate(data)
            with self.assertRaises(ConformanceInputError):ConformanceSuite(data)
        raw=json.dumps(corpus()).replace('"schema_version": 1','"schema_version": 1, "schema_version": 1')
        with self.assertRaises(ConformanceInputError):ConformanceSuite.from_bytes(raw.encode())

    def test_invalid_manifest_versions_types_and_identity(self):
        for key,value in [('schema_version',True),('schema_version',2),('provider','bad/id'),('cases',[]),('cases',{})]:
            data=corpus();data[key]=value
            with self.subTest(key=key,value=value),self.assertRaises(ConformanceInputError):ConformanceSuite(data)
        for key,value in [('api_version',2),('provider_id','other'),('plugin_version','bad version')]:
            data=corpus();data['identity'][key]=value
            with self.subTest(key=key),self.assertRaises(ConformanceInputError):ConformanceSuite(data)

    def test_malformed_json_config_and_diagnostics(self):
        for config in (None,[],{'number':float('nan')},{'obj':object()}):
            data=corpus();data['cases'][0]['config']=config
            with self.assertRaises(ConformanceInputError):ConformanceSuite(data)
        data=corpus();data['cases'][1]['expect']['diagnostics'][0].update(start=True,end=10)
        with self.assertRaises(ConformanceInputError):ConformanceSuite(data)

    def test_suite_size_and_count_bounded(self):
        data=corpus();data['cases'] += [dict(deepcopy(data['cases'][0]),id=f'case{i}') for i in range(64)]
        with self.assertRaises(ConformanceInputError):ConformanceSuite(data)
        with self.assertRaises(ConformanceInputError):ConformanceSuite.from_bytes(b' '* (SUITE_MAX_BYTES+1))

    def test_read_regular_json_only_and_changed_file(self):
        path=self.root/'suite.json';path.write_text(json.dumps(corpus()))
        self.assertEqual(read_suite(path).provider,'demo_check')
        link=self.root/'link';link.symlink_to(path)
        with self.assertRaises(ConformanceInputError):read_suite(link)
        fifo=self.root/'fifo';os.mkfifo(fifo)
        with self.assertRaises(ConformanceInputError):read_suite(fifo)
        with patch('queuetie.provider_conformance.os.stat',return_value=os.stat(self.file)):
            with self.assertRaises(ConformanceInputError):read_suite(path)

    def test_unapproved_and_revoked_do_not_execute(self):
        with self.assertRaises(ProviderTrustError):self.store.authorize(self.artifact())
        auth=self.authorize();self.store.revoke(auth.artifact)
        with patch('queuetie.provider_trust.AuthorizedArtifact.execute',side_effect=AssertionError('executed')):
            report=check_provider(auth,ConformanceSuite(corpus())).to_dict()
        self.assertFalse(report['passed']);self.assertEqual(report['executed_attempts'],0)

    def test_changed_capture_stops_without_refresh(self):
        auth=self.authorize();self.file.write_text(SOURCE+'\n# change\n')
        report=check_provider(auth,ConformanceSuite(corpus())).to_dict()
        self.assertFalse(report['complete']);self.assertEqual(report['executed_attempts'],0)
        self.assertEqual(report['stopped_reason'],'artifact_changed')

    def test_no_implicit_invocation_cache(self):
        with patch('queuetie.provider_resolution.ProviderResolver.invocation',side_effect=AssertionError('cache used')):
            self.assertTrue(self.check()['passed'])

    def test_exact_raw_spec_and_independent_config_inputs(self):
        data=corpus();raw='\ufeff  Ω\r\n${RAW}'
        data['cases'][0].update(spec=raw,config={'nested':{'key':['x']}})
        data['cases'][0]['expect']['description']={'raw':raw}
        before=deepcopy(data);self.assertTrue(self.check(data)['passed']);self.assertEqual(data,before)

    def test_wrong_loaded_provider_identity(self):
        self.file.write_text(SOURCE.replace('provider_id="demo_check"','provider_id="another"'))
        r=self.check();self.assertFalse(r['passed'])
        self.assertEqual(r['cases'][0]['runs'][0]['reason'],'provider_identity_mismatch')

    def test_unsupported_loaded_api(self):
        self.file.write_text(SOURCE.replace('api_version=1','api_version=2'))
        r=self.check();self.assertFalse(r['passed'])
        self.assertEqual(r['cases'][0]['runs'][0]['reason'],'unsupported_api_version')

    def test_declared_version_and_schema_mismatches(self):
        for target,replacement,field in [('plugin_version="1.0.0"','plugin_version="1.1.0"','plugin'),
                ('description_schema="demo_check.model.v1"','description_schema="demo_check.model.v2"','description_schema')]:
            self.file.write_text(SOURCE.replace(target,replacement));r=self.check()
            self.assertFalse(r['passed']);self.assertIn(field,r['cases'][0]['runs'][0]['mismatch_fields'])

    def test_malformed_signature_and_result(self):
        for source,reason in [(SOURCE.replace('*,config','config=None'),'invalid_plugin_interface'),
                              (SOURCE.replace('ModelSpecResult({"raw":raw_spec})','{"raw":raw_spec}'),'invalid_plugin_result')]:
            self.file.write_text(source);r=self.check();self.assertFalse(r['passed'])
            self.assertEqual(r['cases'][0]['runs'][0]['reason'],reason)

    def test_nonfinite_description_fails_strict_boundary(self):
        self.file.write_text(SOURCE.replace('{"raw":raw_spec}','{"raw":float("nan")}'))
        r=self.check();self.assertFalse(r['passed']);self.assertEqual(r['cases'][0]['runs'][0]['reason'],'invalid_plugin_result')

    def test_fresh_worker_nondeterminism_is_detected(self):
        self.file.write_text('import time\n'+SOURCE.replace('{"raw":raw_spec}','{"raw":time.time_ns()}'))
        r=self.check();self.assertFalse(r['passed']);self.assertIn('nondeterministic',r['cases'][0]['issues'])

    def test_expected_config_rejection_is_not_model_rejection(self):
        source=SOURCE.replace('ModelSpecResult, InvalidModelSpecError','ModelSpecResult, InvalidModelSpecError, InvalidProviderConfigError').replace('  if raw_spec=="bad"','  if config:raise InvalidProviderConfigError("invalid config")\n  if raw_spec=="bad"')
        self.file.write_text(source);data=corpus();extra=deepcopy(data['cases'][1]);extra.update(id='configuration',spec='ok',config={'unknown':True})
        extra['expect'].update(status='plugin_error',reason='invalid_provider_config',diagnostics=[{'code':'invalid_provider_config','message':'invalid config','severity':'error'}]);data['cases'].append(extra)
        self.assertTrue(self.check(data)['passed'])

    def test_binary_output_does_not_contaminate_reports(self):
        self.file.write_text('import os\nos.write(1,b"\\x00\\xff")\nos.write(2,b"\\x1b[31m")\n'+SOURCE)
        r=self.check();self.assertTrue(r['passed']);self.assertEqual(r['cases'][0]['runs'][0]['stdout_bytes'],2)
        self.assertNotIn('\x1b',json.dumps(r))

    def test_cancel_before_launch_does_not_execute(self):
        token=CancellationToken();token.cancel()
        r=self.check(cancellation=token);self.assertFalse(r['complete']);self.assertEqual(r['executed_attempts'],0)
        self.assertEqual(r['stopped_reason'],'cancelled')

    def test_worker_timeout_never_passes_negative_case(self):
        self.file.write_text('import time\n'+SOURCE.replace('  if raw_spec=="bad"','  time.sleep(2)\n  if raw_spec=="bad"'))
        r=self.check(user_limits=WorkerLimits(timeout_seconds=0.2));self.assertFalse(r['passed'])
        self.assertEqual(r['cases'][0]['runs'][0]['reason'],'worker_timeout')

    def test_suite_deadline_returns_incomplete(self):
        auth=self.authorize()
        with patch('queuetie.provider_conformance.time.monotonic',side_effect=[0,100]):
            r=check_provider(auth,ConformanceSuite(corpus()),timeout_seconds=1).to_dict()
        self.assertFalse(r['complete']);self.assertEqual(r['stopped_reason'],'suite_timeout')

    def test_invalid_limits_and_repeat_policy(self):
        auth=self.authorize();suite=ConformanceSuite(corpus())
        for repeats in (True,1,6,'2'):
            with self.assertRaises(ConformanceInputError):check_provider(auth,suite,repeats=repeats)
        for timeout in (True,0,float('nan'),301):
            with self.assertRaises(ConformanceInputError):check_provider(auth,suite,timeout_seconds=timeout)
        with self.assertRaises(ValueError):check_provider(auth,suite,user_limits=WorkerLimits(timeout_seconds=1),project_limits={'timeout_seconds':2})

    def test_host_interrupt_is_not_hidden(self):
        auth=self.authorize()
        with patch('queuetie.provider_trust.AuthorizedArtifact.execute',side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):check_provider(auth,ConformanceSuite(corpus()))

    def test_listing_does_not_import_or_execute(self):
        import contextlib,io
        marker=self.root/'loaded';self.file.write_text(f'open({str(marker)!r},"w").write("loaded")\nraise RuntimeError()')
        with contextlib.redirect_stdout(io.StringIO()) as out:
            result=main(['list','--directory',str(self.plugins),'--no-entry-points'])
        self.assertEqual(result,0);self.assertFalse(marker.exists())
        self.assertIn('demo_check',out.getvalue())

    def test_cli_requires_existing_approval_and_prints_no_success_on_error(self):
        import contextlib,io
        candidate=self.artifact().identity['candidate_id'];path=self.root/'suite.json';path.write_text(json.dumps(corpus()))
        args=['check','--directory',str(self.plugins),'--project-root',str(self.project),'--no-entry-points',
              '--candidate',candidate,'--suite',str(path),'--trust-store',str(self.store.directory)]
        with contextlib.redirect_stdout(io.StringIO()) as out,contextlib.redirect_stderr(io.StringIO()) as err:
            result=main(args)
        self.assertEqual(result,2);self.assertEqual(out.getvalue(),'');self.assertFalse(json.loads(err.getvalue())['ok'])
        self.assertFalse(self.store.directory.exists())
        self.authorize()
        with contextlib.redirect_stdout(io.StringIO()) as out,contextlib.redirect_stderr(io.StringIO()) as err:
            result=main(args)
        self.assertEqual(result,0,err.getvalue());self.assertTrue(json.loads(out.getvalue())['data']['passed'])

    def test_file_example_entire_corpus(self):
        self.file.unlink();example=EXAMPLES/'file/demo_tokens.py'
        (self.plugins/example.name).write_bytes(example.read_bytes())
        r=check_provider(self.authorize('demo_tokens'),read_suite(EXAMPLES/'file/corpus.json')).to_dict()
        self.assertTrue(r['passed'],r);self.assertEqual(r['expected_cases'],14)

    def test_checked_in_both_corpora_validate_without_loading_examples(self):
        for path in (EXAMPLES/'file/corpus.json',EXAMPLES/'entry-point/corpus.json'):
            suite=read_suite(path);self.assertEqual(suite.identity.api_version,1)
            self.assertIn('invalid_provider_config',{c['expect']['reason'] for c in suite.to_dict()['cases']})

    def test_identity_version_mismatch_blocks_parser_side_effects(self):
        marker=self.root/'parsed'
        source=SOURCE.replace('plugin_version="1.0.0"','plugin_version="2.0.0"').replace(
            '  if raw_spec=="bad"',f'  open({str(marker)!r},"w").write("parsed")\n  if raw_spec=="bad"')
        self.file.write_text(source);report=self.check()
        self.assertFalse(report['passed']);self.assertFalse(marker.exists())
        self.assertEqual(report['cases'][0]['runs'][0]['reason'],'provider_identity_mismatch')

    def test_cancel_between_attempts_retains_only_completed_observations(self):
        from queuetie.provider_trust import AuthorizedArtifact
        token=CancellationToken();original=AuthorizedArtifact.execute
        def execute(handle,**kw):
            result=original(handle,**kw);token.cancel();return result
        with patch.object(AuthorizedArtifact,'execute',execute):
            r=self.check(cancellation=token)
        self.assertFalse(r['passed']);self.assertFalse(r['complete'])
        self.assertEqual(r['executed_attempts'],1);self.assertEqual(r['stopped_reason'],'cancelled')

    def test_revoke_after_execution_discards_successful_result(self):
        from queuetie.provider_trust import AuthorizedArtifact
        original=AuthorizedArtifact.execute
        def execute(handle,**kw):
            result=original(handle,**kw);self.store.revoke(handle.artifact);return result
        with patch.object(AuthorizedArtifact,'execute',execute):
            r=self.check()
        self.assertFalse(r['complete']);self.assertEqual(r['cases'][0]['runs'],[])
        self.assertIsNotNone(r['stopped_reason'])

    def test_cli_semantic_failure_has_report_exit_one_and_preserves_inputs(self):
        import contextlib,io
        auth=self.authorize();data=corpus();data['cases'][0]['expect']['description']={'raw':'wrong'}
        path=self.root/'suite.json';path.write_text(json.dumps(data))
        before={p:p.read_bytes() for p in self.store.directory.iterdir() if p.is_file()}
        args=['check','--directory',str(self.plugins),'--project-root',str(self.project),'--no-entry-points',
            '--candidate',auth.artifact.identity['candidate_id'],'--suite',str(path),'--trust-store',str(self.store.directory)]
        with contextlib.redirect_stdout(io.StringIO()) as out,contextlib.redirect_stderr(io.StringIO()) as err:
            code=main(args)
        self.assertEqual(code,1);self.assertEqual(err.getvalue(),'')
        report=json.loads(out.getvalue());self.assertTrue(report['ok'])
        self.assertTrue(report['data']['complete']);self.assertFalse(report['data']['passed'])
        self.assertEqual({p:p.read_bytes() for p in before},before)
        self.assertEqual(self.file.read_text(),SOURCE)

    def test_wrong_authorization_provider_is_rejected_before_execution(self):
        data=corpus();data['provider']='another';data['identity']['provider_id']='another'
        with patch('queuetie.provider_trust.AuthorizedArtifact.execute',side_effect=AssertionError('executed')):
            with self.assertRaises(ConformanceInputError):check_provider(self.authorize(),ConformanceSuite(data))

    def test_config_depth_rejected_before_execution(self):
        data=corpus();nested={};data['cases'][0]['config']=nested
        for _ in range(40):nested['next']={};nested=nested['next']
        with self.assertRaises(ConformanceInputError):ConformanceSuite(data)
