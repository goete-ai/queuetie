"""15.07: separate no-model inspection protocol, real workers and hostile peers."""
from dataclasses import replace
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from queuetie.provider_api import Diagnostic
from queuetie.provider_contract import PluginIdentity
from queuetie.provider_inspection import ProviderInspection, encode_inspection_reply, decode_inspection_reply
from queuetie.provider_json import ResultBoundaryError
from queuetie.provider_limits import WorkerLimits, CancellationToken
from queuetie.provider_worker import WorkerTarget, inspect_provider
from queuetie.provider_worker_protocol import inspection_request_message, read_inspection_request
from test_provider_worker import ROOT, source, IDENTITY
from test_provider_worker_protocol import BOOT

HELLO = "send(outgoing,control('hello',token,api_version=1))\ntarget,expected=read_inspection_request(receive(incoming),token)\n"
LOADED = "send(outgoing,control('loaded',token,plugin=identity_data(identity)))\nread_control(receive(incoming),'inspect',token,set())\n"
RESULT = "payload=encode_inspection_reply(ProviderInspection('fixture','loaded',plugin=identity),request_id=token)\n"


class ProviderInspectionTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='qt inspect worker ');self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.marker=self.root/'parsed'
        self.target=self.write(source(f"open({str(self.marker)!r},'w').write('parsed')\nraise AssertionError('parser called')"))

    def write(self,code):
        path=self.root/'fixture.py';path.write_text(code)
        return WorkerTarget('fixture','file',str(path),hashlib.sha256(path.read_bytes()).hexdigest())

    def fake(self,program,expected=None):
        def cmd(incoming,outgoing,token):
            prefix=(BOOT+'from queuetie.provider_worker_protocol import read_inspection_request\n'
                    +'from queuetie.provider_inspection import ProviderInspection,encode_inspection_reply\n')
            return [sys.executable,'-I','-S','-B','-u','-c',prefix+program,str(incoming),str(outgoing),token]
        with patch('queuetie.provider_worker._worker_command',side_effect=cmd):
            return inspect_provider(self.target,approved=True,expected_plugin=expected)

    def protocol_error(self,result):
        self.assertEqual(result.inspection.status,'plugin_error',result)
        self.assertEqual(result.inspection.reason,'worker_protocol_error',result)
        self.assertTrue(result.cleanup.leader_reaped)
        self.assertFalse(self.marker.exists())

    def test_request_has_no_model_config_or_implicit_parser_arguments(self):
        packet=inspection_request_message(self.target,request_id='test',expected_plugin=IDENTITY)
        self.assertEqual(read_inspection_request(packet,'test'),(self.target,IDENTITY))
        data=json.loads(packet)
        self.assertEqual(data['kind'],'inspect_request')
        for field in ('model_override','spec','config','approved'):
            self.assertNotIn(field,data)
            mutated=dict(data,**{field:None})
            with self.assertRaises(ResultBoundaryError):read_inspection_request(json.dumps(mutated).encode(),'test')

    def test_request_rejects_wrong_versions_duplicates_and_identity(self):
        packet=inspection_request_message(self.target,request_id='test',expected_plugin=None)
        for key,value in [('kind','request'),('request_id','other'),('api_version',True),('api_version',2),
                          ('protocol_version',2),('target',{}),('expected_plugin',{'api_version':1})]:
            with self.subTest(key=key,value=value),self.assertRaises(ResultBoundaryError):
                doc=json.loads(packet);doc[key]=value
                read_inspection_request(json.dumps(doc).encode(),'test')
        with self.assertRaises(ResultBoundaryError):
            read_inspection_request(packet.replace(b'"api_version":1',b'"api_version":1,"api_version":1'),'test')

    def test_outcomes_enforce_typed_identity_and_no_parser_claims(self):
        for status,reason,plugin,diagnostics in [('loaded',None,None,()),('loaded','reason',IDENTITY,()),
                ('loaded',None,IDENTITY,(Diagnostic('warning','not a parser','warning'),)),
                ('unvalidated','provider_untrusted',None,(Diagnostic('bad','bad'),)),
                ('plugin_error',[],None,()),([],None,None,()),('plugin_error','invalid_model_spec',None,())]:
            with self.subTest(status=status,reason=reason),self.assertRaises(ResultBoundaryError):
                ProviderInspection('fixture',status,reason,plugin,diagnostics)
        result=ProviderInspection('fixture','loaded',plugin=IDENTITY)
        payload=encode_inspection_reply(result,request_id='test')
        self.assertEqual(decode_inspection_reply(payload,request_id='test',provider='fixture',expected_plugin=IDENTITY),result)
        report=result.to_dict();report['plugin']['version']='mutated'
        self.assertEqual(result.plugin,IDENTITY)
        for key,value in [('provider','other'),('parser_called',True),('scope','model_validation'),('diagnostics',[{}])]:
            with self.subTest(key=key),self.assertRaises(ResultBoundaryError):
                doc=json.loads(payload);doc['inspection'][key]=value
                decode_inspection_reply(json.dumps(doc).encode(),request_id='test',provider='fixture',expected_plugin=IDENTITY)

    def test_unapproved_inspection_does_not_read_or_spawn(self):
        self.root.joinpath('fixture.py').unlink()
        with patch('queuetie.provider_worker.subprocess.Popen',side_effect=AssertionError('spawn')):
            report=inspect_provider(self.target,approved=False)
        self.assertEqual(report.inspection.status,'unvalidated');self.assertIsNone(report.pid)
        self.assertEqual((report.stdout,report.stderr),(b'',b''))

    def test_real_inspection_imports_only_once_in_fresh_worker_and_never_parses(self):
        for _ in range(2):
            report=inspect_provider(self.target,approved=True,expected_plugin=IDENTITY)
            self.assertEqual(report.inspection.status,'loaded',report)
            self.assertEqual(report.inspection.plugin,IDENTITY);self.assertNotEqual(report.pid,os.getpid())
            self.assertEqual(report.returncode,0);self.assertTrue(report.cleanup.leader_reaped)
            self.assertFalse(self.marker.exists());self.assertFalse(report.inspection.to_dict()['parser_called'])

    def test_import_binary_output_is_captured_not_protocol(self):
        target=self.write(source("raise AssertionError('parse')",prelude="os.write(1,b'import\\xff');os.write(2,b'error\\x00')"))
        result=inspect_provider(target,approved=True)
        self.assertEqual(result.inspection.status,'loaded',result)
        self.assertEqual(result.stdout,b'import\xff');self.assertEqual(result.stderr,b'error\x00')

    def test_identity_and_interface_failures_do_not_reach_parser(self):
        for code,reason in [(source(provider='other'),'provider_identity_mismatch'),
                            (source(version=2),'unsupported_api_version'),
                            ('plugin=object()','invalid_plugin_interface'),
                            ('raise RuntimeError("import")','import_failed'),
                            ('raise SystemExit(42)','worker_terminated')]:
            with self.subTest(reason=reason,code=code):
                result=inspect_provider(self.write(code),approved=True)
                self.assertEqual(result.inspection.status,'plugin_error',result)
                self.assertEqual(result.inspection.reason,reason,result)
                self.assertFalse(self.marker.exists())

    def test_user_limits_cover_import_and_cancellation_without_a_model(self):
        token=CancellationToken();token.cancel()
        with patch('queuetie.provider_worker.subprocess.Popen',side_effect=AssertionError('spawn')):
            result=inspect_provider(self.target,approved=True,cancellation=token)
        self.assertEqual(result.inspection.reason,'worker_cancelled')
        result=inspect_provider(self.write('import time; time.sleep(20)'),approved=True,
                                user_limits=WorkerLimits(timeout_seconds=.25))
        self.assertEqual(result.inspection.reason,'worker_timeout');self.assertTrue(result.cleanup.leader_reaped)
        result=inspect_provider(self.write(source(prelude="os.write(1,b'x'*4096)")),approved=True,
                                user_limits=WorkerLimits(capture_max_bytes=1024))
        self.assertEqual(result.inspection.reason,'worker_output_limit');self.assertLessEqual(len(result.stdout),1024)

    def test_expected_loaded_identity_is_checked_before_inspect_ack(self):
        result=self.fake(HELLO+"identity=PluginIdentity(1,'fixture','changed','fixture.model.v1')\n"+LOADED
                         +f"open({str(self.marker)!r},'w').write('ack')\n",expected=IDENTITY)
        self.protocol_error(result)

    def test_success_before_loaded_exchange_is_rejected(self):
        self.protocol_error(self.fake(HELLO+RESULT+'send(outgoing,payload)'))

    def test_wrong_ack_mode_cannot_turn_inspection_into_parsing(self):
        bad=LOADED.replace("'inspect'","'parse'")
        result=self.fake(HELLO+bad+RESULT+'send(outgoing,payload)')
        self.assertEqual(result.inspection.status,'plugin_error')
        self.assertFalse(self.marker.exists())

    def test_reply_correlation_identity_and_semantics_are_bound(self):
        for mutation in ["doc['request_id']='other'", "doc['inspection']['plugin']['version']='changed'",
                         "doc['inspection']['provider']='other'", "doc['inspection']['parser_called']=True",
                         "doc['inspection']['scope']='model_validation'", "doc['inspection']['description']={}",
                         "doc['kind']='provider_result'"]:
            with self.subTest(mutation=mutation):
                result=self.fake(HELLO+LOADED+RESULT+'doc=json.loads(payload)\n'+mutation+
                                 '\nsend(outgoing,json.dumps(doc).encode())',expected=IDENTITY)
                self.protocol_error(result)

    def test_trailing_truncated_or_abnormal_exit_rejects_success(self):
        for tail in ['send(outgoing,payload);send(outgoing,payload)',
                     'os.write(outgoing,frame(payload)[:-1])',
                     'send(outgoing,payload);os._exit(9)']:
            with self.subTest(tail=tail):
                result=self.fake(HELLO+LOADED+RESULT+tail)
                self.assertEqual(result.inspection.status,'plugin_error',result)
                self.assertIn(result.inspection.reason,{'worker_protocol_error','worker_terminated'})
                self.assertTrue(result.cleanup.leader_reaped)

    def test_valid_control_on_stdout_never_substitutes_for_protocol(self):
        result=self.fake("print(control('hello',token,api_version=1).decode())")
        self.assertEqual(result.inspection.reason,'worker_terminated')
        self.assertIn(b'hello',result.stdout)
